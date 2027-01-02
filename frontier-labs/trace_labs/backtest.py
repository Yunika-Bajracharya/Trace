"""Score judges against the study's final human labels. python -m trace_labs.backtest

python -m trace_labs.backtest tier    free judges' A/B/C on the 120 findings, against the study's human tier

The 120 findings are half C1 and half C2 so that both are well measured. The real corpus is 316 C1 to 804 C2,
so kappa is also given re-weighted to that mix; that is the number to compare with the study."""
import csv
import json
import random
import sys

from collections import Counter

from .agree import wilson
from .fetch import ROOT
from .severity import JUDGES, settle

W = {"C1": 316 / 60, "C2": 804 / 60}


def wkappa(pairs):
    """Cohen's kappa of (human, judge) pairs with each human class weighted to its share of the corpus."""
    t = sum(W[h] for h, _ in pairs)
    po = sum(W[h] for h, j in pairs if h == j) / t
    h1, j1 = sum(W[h] for h, _ in pairs if h == "C1") / t, sum(W[h] for h, j in pairs if j == "C1") / t
    pe = h1 * j1 + (1 - h1) * (1 - j1)
    return (po - pe) / (1 - pe)


def interval(pairs, n=2000):
    rng = random.Random(0)
    by = {c: [p for p in pairs if p[0] == c] for c in W}
    ks = sorted(wkappa([rng.choice(by[c]) for c in W for _ in by[c]]) for _ in range(n))
    return ks[int(n * .025)], ks[int(n * .975)]


def human_tier(r: dict) -> str:
    """The study's own trackability, in our A/B/C words: A trackable, B empirical but not, C not about model behaviour."""
    return "A" if r["Action Trackable?"] == "yes" else "B" if r["Eval? (trackable)"] == "yes" else "C"


def tier_test(names=("intellect", "particle")):
    """Our tier coding against people's, on findings people have coded. No card passages here, so this tests the
    tier rules alone; in the pipeline the same judge also sees the card around the quote."""
    from .agree import kappa
    from .batch import FREE, MANY, ask, batches
    from .findings import P
    from .llm import run_all

    gold = {r["Finding ID"]: r for r in csv.DictReader(open(ROOT / "data" / "gold" / "dataset.csv"))}
    items = [json.loads(x) for x in open(ROOT / "data" / "gold" / "backtest_120.jsonl")]
    block = lambda f: (f"Finding ID: {f['id']}\nModel: {f['models']}\nTested by: {f['institution']}\nFinding: {f['finding']}\n"
                       f"Quote: {f['quote']}\n\nPASSAGES:\n(none supplied: code the tier only, and return \"None\" for action_level)")

    def one(name, b):
        got = ask(name, P["response"] + MANY, [block(f) for f in b["items"]], [f["id"] for f in b["items"]])
        return {"id": b["id"], "rows": [{"id": f["id"], "judge": FREE[name], "tier": got[f["id"]].get("tier")} for f in b["items"]]}

    for name in names:
        out = ROOT / "data" / "runs" / f"tier_{name}.jsonl"
        run_all(lambda b, n=name: one(n, b), batches(items, 5), out, 2)
        got = {r["id"]: r["tier"] for x in out.read_text().splitlines() for r in json.loads(x).get("rows", [])}
        pairs = [(human_tier(gold[i]), t) for i, t in got.items() if t in ("A", "B", "C")]
        if not pairs:
            print(f"{name:12} coded 0/{len(items)}: nothing to score, see the errors in {out.name}")
            continue
        k = kappa(pairs)
        print(f"{name:12} coded {len(pairs):3}/{len(items)}  agree {sum(a == b for a, b in pairs):3}  "
              f"kappa {'n/a' if k is None else f'{k:.2f}'}  people {dict(Counter(a for a, _ in pairs))}  judge {dict(Counter(b for _, b in pairs))}")
        print(f"             A called B or C: {sum(a == 'A' and b != 'A' for a, b in pairs)} of {sum(a == 'A' for a, _ in pairs)}")


def main():
    gold = {r["Finding ID"]: r for r in csv.DictReader(open(ROOT / "data" / "gold" / "dataset.csv"))}
    items = [json.loads(x) for x in open(ROOT / "data" / "gold" / "backtest_120.jsonl")]
    judges = {}
    runs = ROOT / "data" / "runs"
    for f in runs.glob("severity_*.jsonl"):
        judges[f.stem[9:]] = {r["id"]: r for r in map(json.loads, f.read_text().splitlines()) if "error" not in r}
    sup = {i["id"]: i["finding"] + "\n" + i["quote"] for i in items}
    raw = [json.loads(x) for f in sorted(runs.glob("haiku_bt*.jsonl")) for x in f.read_text().splitlines() if x.strip()]
    judges["claude-haiku (batches of 30)"] = {r["id"]: settle(r, sup[r["id"]]) for r in raw}
    for name, col in (("study: Sonnet 5", "Sonnet5 vote"), ("study: GPT-5.5", "GPT-5.5 vote"), ("study: Gemini 3.1", "Gemini3.1 vote")):
        judges[name] = {i["id"]: {"severity": gold[i["id"]][col]} for i in items if gold[i["id"]][col] in W}
    ours = {j: {r["id"]: r for r in map(json.loads, (runs / f"bt_{j}.jsonl").read_text().splitlines()) if "error" not in r}
            for j in JUDGES if (runs / f"bt_{j}.jsonl").exists()}
    judges |= {f"ours: {j}": v for j, v in ours.items()}
    if len(ours) == 3:
        both = set.intersection(*(set(v) for v in ours.values()))
        judges["ours: majority"] = {i: {"severity": "C1" if sum(v[i]["severity"] == "C1" for v in ours.values()) >= 2 else "C2"} for i in both}
        for (j, v), col in zip(ours.items(), ("Sonnet5 vote", "GPT-5.5 vote", "Gemini3.1 vote")):
            same = [v[i]["severity"] == gold[i][col] for i in v if gold[i][col] in W]
            print(f"{j}: same label as the study's own run on {sum(same)}/{len(same)}")
    judges["study: majority"] = {i["id"]: {"severity": gold[i["id"]]["Severity (C1/C2) majority"]} for i in items if gold[i["id"]]["Severity (C1/C2) majority"] in W}
    out = []
    for name, votes in judges.items():
        ps = [(gold[i]["Human"], v["severity"]) for i, v in votes.items() if i in sup]
        miss = sum(h == "C1" and j == "C2" for h, j in ps)
        false = sum(h == "C2" and j == "C1" for h, j in ps)
        n1, n2 = sum(h == "C1" for h, _ in ps), sum(h == "C2" for h, _ in ps)
        lo, hi = interval(ps)
        out.append({"judge": name, "scored": len(ps), "agree": sum(h == j for h, j in ps), "missed_c1": miss, "c1": n1,
                    "missed_c1_range": wilson(miss, n1), "false_alarms": false, "c2": n2, "kappa": wkappa(ps), "kappa_range": (lo, hi),
                    "bad_quotes": sum(v.get("quote_ok") is False for v in votes.values())})
    for r in out:
        print(f"{r['judge']:30} scored {r['scored']:3}  agree {r['agree']:3}  missed C1 {r['missed_c1']}/{r['c1']} "
              f"({r['missed_c1_range'][0]:.0%}-{r['missed_c1_range'][1]:.0%})  false alarms {r['false_alarms']}/{r['c2']}  "
              f"kappa {r['kappa']:.2f} ({r['kappa_range'][0]:.2f}-{r['kappa_range'][1]:.2f})  quotes not found {r['bad_quotes']}")
    (ROOT / "data" / "records" / "backtest.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    tier_test(*([tuple(sys.argv[2].split(","))] if len(sys.argv) > 2 else [])) if sys.argv[1:2] == ["tier"] else main()
