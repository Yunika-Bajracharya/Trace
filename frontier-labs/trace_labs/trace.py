"""Have the labs answered old findings since the study closed on 29 Aug 2026?

python -m trace_labs.trace run          three judges read the most relevant passages of each lab's later cards
python -m trace_labs.trace build        majority -> data/records/new_responses.json
python -m trace_labs.trace later LAB    the same search for our own card findings, on free models
python -m trace_labs.trace later-build  -> data/records/later_responses.json

Takes the study's trackable findings with no company response, for the five labs in Run1. "None" here means none found in the
system cards and safety reports we read, not in everything the lab has published.
"""
import csv
import json
import math
import re
import sys
from collections import Counter

from .cards import DIR
from .fetch import ROOT
from .findings import RUNS, cards, majority, panel, votes
from .llm import chat_json
from .severity import JUDGES
from .text import norm, quote_in

CUTOFF = "2026-08-29"
LAB = {"OpenAI": "OpenAI", "Anthropic": "Anthropic", "Google": "Google DeepMind", "Meta": "Meta", "xAI": "SpaceXAI"}
PROMPT = (ROOT / "trace_labs/prompts/trace_v1.txt").read_text()


def words(s):
    return re.findall(r"[a-z][a-z0-9.\-]{2,}", s.lower())


class Index:
    """BM25 over ~250-word passages of one lab's cards. `when` holds each passage's card date, so a
    search can be limited to what the lab published AFTER a finding appeared."""

    def __init__(self, lab, since=CUTOFF):
        self.docs, self.when, self.date_of = [], [], {}
        for c in cards(since):
            f = DIR / f"{c['id']}.txt"
            if c["lab"] == lab and f.exists():
                self.date_of[c["id"]] = c["date"]
                w = f.read_text().split()
                new = [(f"{c['id']}:{i}", " ".join(w[i:i + 300])) for i in range(0, len(w), 250)]
                self.docs += new
                self.when += [c["date"]] * len(new)
        self.tf = [Counter(words(t)) for _, t in self.docs]
        self.df = Counter(x for t in self.tf for x in t)
        self.avg = sum(sum(t.values()) for t in self.tf) / max(1, len(self.tf))

    def top(self, query, name, k=10, after=None):
        q, n = set(words(query)), len(self.docs)
        allowed = [i for i in range(n) if not after or self.when[i] > after]
        def score(t):
            L = sum(t.values())
            return sum(math.log(1 + (n - self.df[x] + .5) / (self.df[x] + .5)) * t[x] * 2.2 / (t[x] + 1.2 * (.25 + .75 * L / self.avg)) for x in q if x in t)
        ranked = sorted(allowed, key=lambda i: -score(self.tf[i]))
        named = [i for i in ranked if name and re.search(name, self.docs[i][1])][:5]  # passages naming the evaluator always get read
        return [self.docs[i] for i in dict.fromkeys(named + ranked[:k])]


def items():
    rows = [r for r in csv.DictReader(open(ROOT / "data/gold/dataset.csv"))
            if r["Eval? (trackable)"] == "yes" and r["Action Level"] == "None" and r["Accountable Developer (Table F.4)"] in LAB]
    ix = {l: Index(l) for l in LAB.values()}
    out = []
    for r in rows:
        lab = LAB[r["Accountable Developer (Table F.4)"]]
        inst = "|".join(re.escape(x.strip()) for x in re.split(r"[;+/]|\(.*?\)", r["Institution"]) if len(x.strip()) > 3)
        inst += "|AISI|AI Security Institute" if "UK AI" in r["Institution"] else ""
        ps = ix[lab].top(" ".join([r["Finding"], r["Finding Quote"], r["Domain"]]), inst)
        out.append({"id": r["Finding ID"], "lab": lab, "evaluator": r["Institution"], "models": r["Models / Systems"], "date": r["Publication Date"],
                    "finding": r["Finding"], "severity": r["Human"], "url": r["Source URL"], "passages": ps})
    return out


def check(model, f):
    ctx = "\n\n".join(f"[{i}]\n{t}" for i, t in f["passages"])
    raw = chat_json(model, PROMPT, f"Developer: {f['lab']}\nEvaluator: {f['evaluator']}\nPublished: {f['date']}\nModels: {f['models']}\n"
                    f"FINDING: {f['finding']}\n\nPASSAGES FROM {f['lab']}'S LATER DOCUMENTS:\n{ctx}")
    act = raw.get("action_level")
    if act not in ("None", "Acknowledged", "Partial", "Substantive"):
        raise ValueError("value outside the codebook: " + json.dumps(raw)[:200])
    ok = act == "None" or quote_in(raw.get("quote") or "", norm(ctx))
    return {"id": f["id"], "judge": model, "action_level": act if ok else "None", "quote_missing": not ok, "attribution": raw.get("attribution"),
            "passage": raw.get("passage"), "quote": raw.get("quote"), "reason": raw.get("reason")}


def card_items(lab, since="2026-01-01"):
    """Our own findings from outside testers, each searched only in what the lab published after that card.
    A lab answering its own test is a different question, so those are left out."""
    rows = [json.loads(x) for x in (ROOT / "data/records/card_findings.jsonl").read_text().splitlines()]
    rows = [r for r in rows if r["lab"] == lab and not r["own"]]
    ix = Index(lab, since)
    out = []
    for r in rows:
        inst = re.escape(r["institution"]) if len(r["institution"]) > 3 else ""
        ps = ix.top(" ".join([r["finding"], r["quote"], r["area"]]), inst, after=r["date"])
        if ps:  # nothing published later means nothing to find, which is not the same as no response
            # The id carries the newest document searched, so when the lab publishes another card the
            # finding gets a new id and is searched again instead of being skipped as already done.
            searched_to = max(ix.date_of[p[0].split(":")[0]] for p in ps)
            out.append({"id": f"{r['id']}@{searched_to}", "lab": lab, "evaluator": r["institution"], "models": r["models"],
                        "date": r["date"], "finding": r["finding"], "severity": r["codes"]["severity"],
                        "url": r["url"], "searched_to": searched_to, "passages": ps})
    print(f"{lab}: {len(rows)} findings by outside testers, {len(out)} have later documents to search")
    return out


def later(lab, names=("intellect", "particle")) -> int:
    from .batch import FREE
    from .llm import run_all
    its = card_items(lab)
    return sum(run_all(lambda f, m=FREE[n]: check(m, f), its, RUNS / f"later_{lab.lower()}_{n}.jsonl", 2) for n in names)


def cited_date(passages, dates, after):
    """Date of the first document a judge cites, in whatever shape it wrote the passage id. None if it cites none we could have shown it."""
    for card in re.findall(r"([\w.-]+):\d+", " ".join(map(str, passages))):
        if dates.get(card, "") > after:
            return dates[card]


def later_build(names=("intellect", "particle")):
    """Two free judges. They must agree that there is a response, and on its level, or it is left for a person.
    Works from the saved answers of every lab and never needs card text: on GitHub each lab runs on a clean
    machine with only its own cards, and must not wipe what was found for the others."""
    from .batch import FREE
    from .findings import pair
    seen = {}  # finding id -> newest document searched -> judge -> answer
    for f in RUNS.glob("later_*.jsonl"):
        n = f.stem.rsplit("_", 1)[1]
        for r in map(json.loads, f.read_text().splitlines()):
            if "error" not in r:
                i, searched_to = r["id"].split("@")
                seen.setdefault(i, {}).setdefault(searched_to, {})[n] = r
    dates, out = {c["id"]: c["date"] for c in cards("")}, []
    for f in map(json.loads, (ROOT / "data/records/card_findings.jsonl").read_text().splitlines()):
        done = [d for d, got in seen.get(f["id"], {}).items() if all(n in got for n in names)]
        if not done:
            continue
        searched_to = max(done)  # the newest search both judges finished; a failed one leaves the last answer standing
        got = seen[f["id"]][searched_to]
        level = pair(*(got[n]["action_level"] for n in names))
        yes = [got[n] for n in names if got[n]["action_level"] != "None"]
        responded = level not in ("None", "split")
        out.append({k: f[k] for k in ("id", "lab", "date", "models", "finding", "url")} |
                   {"evaluator": f["institution"], "severity": f["codes"]["severity"], "searched_to": searched_to,
                    # no citation we can use: all we can say is "by the newest document searched"
                    "response_date": (cited_date([r.get("passage") for r in yes], dates, f["date"]) or searched_to) if responded else None,
                    "action_level": level, "responded": responded,
                    "votes": {FREE[n]: got[n]["action_level"] for n in names},
                    "evidence": [{k: r[k] for k in ("judge", "attribution", "passage", "quote", "reason")} for r in yes],
                    "searched": "the lab's own later system cards only", "provisional": True, "human_reviewed": False})
    out.sort(key=lambda r: (r["lab"], r["date"]))
    (ROOT / "data/records/later_responses.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(len(out), "findings searched in later documents;", Counter(r["action_level"] for r in out))


def build():
    v, its = votes("trace", "action_level"), {f["id"]: f for f in items()}
    raw = {j: {r["id"]: r for r in map(json.loads, (RUNS / f"trace_{j}.jsonl").read_text().splitlines())} for j in JUDGES}
    rows = []
    for i, f in its.items():
        # Two of three must say there IS a response; its level is then the majority or middle value.
        yes = [j for j, a in v.get(i, {}).items() if a != "None"]
        rows.append({k: f[k] for k in ("id", "lab", "evaluator", "date", "models", "finding", "severity", "url")} |
                    {"responded": len(yes) >= 2, "action_level": majority(v.get(i, {})), "votes": v.get(i, {}),
                     "evidence": [{k: raw[j][i][k] for k in ("judge", "attribution", "passage", "quote", "reason")} for j in yes], "human_reviewed": False})
    (ROOT / "data/records/new_responses.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    print(len(rows), "unanswered findings;", Counter((r["lab"], r["responded"]) for r in rows), Counter(len(r["evidence"]) for r in rows))


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"run": lambda: panel(check, items(), "trace"), "build": build,
     "later": lambda: later(sys.argv[2]), "later-build": later_build}[cmd]()
