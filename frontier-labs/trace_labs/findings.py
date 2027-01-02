"""System cards to findings, with models from three companies.

python -m trace_labs.findings extract [SINCE]   Gemini reads every card, GPT adds what it missed; code checks each quote
python -m trace_labs.findings list [SINCE]      everything extracted, no labels yet -> data/records/card_findings_unlabelled.csv
python -m trace_labs.findings severity [SINCE]  the study's three judges, with the study's prompt
python -m trace_labs.findings response [SINCE]  the same three judges code tier, developer action and whether it was tested
python -m trace_labs.findings build-free        the same from two free judges (see batch.py), marked provisional
python -m trace_labs.findings build             majority votes -> data/records/card_findings.jsonl
SINCE is a date such as 2026-08-29; cards before it are left out.
"""
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .cards import CARDS, DIR
from .fetch import ROOT
from .llm import chat_json, run_all
from .records import AREAS, STATUS
from .severity import JUDGES, judge
from .text import norm, quote_in

RUNS, OUT = ROOT / "data" / "runs", ROOT / "data" / "records"
P = {n: (ROOT / "trace_labs" / "prompts" / f"{n}_v1.txt").read_text() for n in ("extract", "review", "response")}
READER, REVIEWER = "google/gemini-3.1-pro-preview", "openai/gpt-5.6-terra"
def cards(since="", lab=""):
    """In-scope cards only. 'product' marks image, sound, voice and classifier cards, outside the frontier text and agent scope."""
    return [c for c in json.loads(CARDS.read_text()) if c.get("scope", "frontier") == "frontier"
            and (not lab or c["lab"] == lab) and (c["date"] or "9") >= since[:len(c["date"]) or None]]


def sections(text: str, size: int = 9000):
    """Split on page or heading boundaries into pieces of about `size` words."""
    parts, cur, n = [], [], 0
    for block in re.split(r"(?m)^(?=\[page \d+\]|#{1,3} )", text):
        w = len(block.split())
        if cur and n + w > size:
            parts.append("".join(cur))
            cur, n = [], 0
        cur.append(block)
        n += w
    return parts + ["".join(cur)] if cur else parts


def read_section(s: dict, READER=READER, REVIEWER=REVIEWER) -> dict:
    """One section, two readers. A finding whose quote is not in the section is dropped and counted."""
    head = f"Developer: {s['lab']}\nDocument: {s['card']} ({s['date'] or '2026'})\n\nSECTION:\n{s['text']}"
    first = chat_json(READER, P["extract"], head, 16000)["findings"]
    listed = json.dumps([{"finding": f["finding"], "quote": f["quote"]} for f in first], ensure_ascii=False)
    second = chat_json(REVIEWER, P["review"] + P["extract"], f"{head}\n\nALREADY LISTED:\n{listed}", 16000)["findings"]
    rows = [{**f, "found_by": who} for who, fs in (("reader", first), ("reviewer", second)) for f in fs]
    good = [f for f in rows if quote_in(f["quote"], s["text"])]
    return {"id": s["id"], "card": s["card"], "readers": [READER, REVIEWER], "findings": good, "bad_quotes": len(rows) - len(good),
            "bad_by": Counter(f["found_by"] for f in rows if f not in good)}


def extract(since, readers=(READER, REVIEWER), workers=24, lab=""):
    todo = []
    for c in cards(since, lab):
        f = DIR / f"{c['id']}.txt"
        if not f.exists():  # said out loud, and build() lists it as unread
            print("NOT READ, no text saved:", c["id"], flush=True)
            continue
        todo += [{"id": f"{c['id']}#{i}", "card": c["id"], "lab": c["lab"], "date": c["date"], "text": t}
                 for i, t in enumerate(sections(f.read_text()))]
    print(len(todo), "sections", flush=True)
    return run_all(lambda x: read_section(x, *readers), todo, RUNS / "extract.jsonl", workers)


def load(since="", merged=True) -> list[dict]:
    """Extracted findings as judge input. The same quote twice in one card is one finding, and so is a merged group."""
    meta, seen, out = {c["id"]: c for c in cards(since)}, set(), []
    for r in map(json.loads, (RUNS / "extract.jsonl").read_text().splitlines()):
        if "error" in r or r["card"] not in meta:
            continue
        for f in r["findings"]:
            key = (r["card"], norm(f["quote"]))
            if key in seen:
                continue
            seen.add(key)
            c = meta[r["card"]]
            dev = f["evaluator"].strip().lower() in ("developer", c["lab"].lower(), "")
            out.append({**f, "id": "CARD-" + hashlib.sha1("|".join(key).encode()).hexdigest()[:8], "card": r["card"], "lab": c["lab"],
                        "date": c["date"], "url": c["url"], "own": dev, "domain": f["area"],
                        "institution": c["lab"] if dev else f["evaluator"]})
    if merged:
        out = drop_repeats(out)
    return out


def same_result(a: dict, b: dict) -> bool:
    """Same card, same tester, same exact figure (three digits or more, such as 84.6) and a good overlap in words.
    Strict on purpose: grouping by a model, or by wording alone, joined different problems."""
    if a["card"] != b["card"] or a["institution"] != b["institution"]:
        return False
    fig = lambda f: set(re.findall(r"(?<![\d.])(?:\d{2,}\.\d+|\d\.\d{2,})(?![\d.])", f["finding"]))
    wa, wb = (set(re.findall(r"[a-z]{4,}", f["finding"].lower())) for f in (a, b))
    return bool(fig(a) & fig(b)) and len(wa & wb) / max(1, len(wa | wb)) >= .25


def drop_repeats(fs: list[dict]) -> list[dict]:
    kept = []
    for f in fs:
        twin = next((k for k in kept if same_result(k, f)), None)
        if twin:
            twin["also"].append(f["id"])
        else:
            kept.append(f | {"also": []})
    return kept


def around(card: str, quote: str, width: int = 4000) -> str:
    """The card text around the quote, so a judge sees what the developer said next to the result."""
    t = norm((DIR / f"{card}.txt").read_text())
    i = t.find(norm(quote)[:60])
    return t[max(0, i - width // 2): i + width] if i >= 0 else ""


def response_block(f: dict) -> str:
    return (f"Developer: {f['lab']}\nModel: {f['models']}\nTested by: {f['institution']}\nFinding: {f['finding']}\nQuote: {f['quote']}\n\n"
            f"PASSAGES:\n{around(f['card'], f['quote'])}")


def coded(model: str, i: str, raw: dict, block: str) -> dict:
    """Check one reply against the codebook and the passage. No quote, no value: an unsupported claim falls back to the weaker code."""
    ctx = block.split("PASSAGES:\n", 1)[1]
    act, tested = raw.get("action_level"), raw.get("fix_tested")
    if act not in STATUS or tested not in ("outside", "lab", "not_stated") or raw.get("tier") not in ("A", "B", "C"):
        raise ValueError("value outside the codebook: " + json.dumps(raw)[:200])
    bad_act = act in ("Substantive", "Partial") and not quote_in(raw.get("action_quote") or "", ctx)
    bad_test = tested != "not_stated" and not quote_in(raw.get("tested_quote") or "", ctx)
    return {"id": i, "judge": model, "tier": raw["tier"], "action_level": "Acknowledged" if bad_act else act,
            "action_quote": raw.get("action_quote", ""), "fix_tested": "not_stated" if bad_test else tested,
            "tested_quote": raw.get("tested_quote", ""), "downgraded": bad_act or bad_test, "reason": raw.get("reason", "")}


def respond(model: str, f: dict) -> dict:
    block = response_block(f)
    return coded(model, f["id"], chat_json(model, P["response"], block), block)


def loose_numbers(f: dict) -> list[str]:
    """Numbers in the AI-written sentence that are nowhere near its quote in the card. Model names are taken out first."""
    ctx = around(f["card"], f["quote"], 12000).replace(",", "")
    said = re.sub(r"(?i)(gpt|claude|gemini|grok|opus|sonnet|haiku|fable|mythos|sol|terra|luna|astra|bench)[\w .-]*?\d+(\.\d+)*", " ", f["finding"]).replace(",", "")
    return [n for n in re.findall(r"\d+(?:\.\d+)?", said) if not re.search(rf"(?<![\d.]){re.escape(n)}(?:\.0+)?(?![\d]|\.\d)", ctx)]


def listing(since):
    """For people to read before any label exists. Exact repeats are out; the same issue can still appear twice."""
    fs, read = load(since, merged=False), {json.loads(x)["card"] for x in (RUNS / "extract.jsonl").read_text().splitlines()}
    cols = ["id", "lab", "card", "date", "institution", "own", "area", "models", "access", "finding", "quote", "found_by", "check_numbers", "url"]
    for f in fs:
        f["check_numbers"] = " ".join(loose_numbers(f))
    with (OUT / "card_findings_unlabelled.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(fs, key=lambda x: (x["own"], x["lab"], x["date"], x["card"])))
    print(len(fs), "findings,", sum(not f["own"] for f in fs), "by outside organisations;", len({f["card"] for f in fs}), "cards with findings;",
          sum(bool(f["check_numbers"]) for f in fs), "with a number to check by hand")
    print("not read yet:", [c["id"] for c in cards(since) if c["id"] not in read])


def panel(fn, items, name):
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(lambda j: run_all(lambda f: fn(JUDGES[j], f), items, RUNS / f"{name}_{j}.jsonl"), JUDGES))


def votes(name: str, field: str) -> dict:
    """id -> {judge: value}, errors left out."""
    v = {}
    for j in JUDGES:
        p = RUNS / f"{name}_{j}.jsonl"
        for r in map(json.loads, p.read_text().splitlines()) if p.exists() else ():
            if "error" not in r:
                v.setdefault(r["id"], {})[j] = r[field]
    return v


ORDER = ["None", "Acknowledged", "Partial", "Substantive"]


def majority(v: dict):
    """Two of three. Three different action levels take the middle one; anything else without a majority is 'split'."""
    if len(v) < 3:
        return "incomplete"
    top, n = Counter(v.values()).most_common(1)[0]
    if n >= 2:
        return top
    return sorted(v.values(), key=ORDER.index)[1] if all(x in ORDER for x in v.values()) else "split"


def build():
    fs = load()
    V = {k: votes(n, k) for n, k in (("sev", "severity"), ("resp", "tier"), ("resp", "action_level"), ("resp", "fix_tested"))}
    doms = votes("sev", "domains")
    q = {j: {r["id"]: r for r in map(json.loads, (RUNS / f"resp_{j}.jsonl").read_text().splitlines())} for j in JUDGES}
    rows = []
    for f in fs:
        i = f["id"]
        if i not in V["severity"]:
            continue
        codes = {k: majority(v.get(i, {})) for k, v in V.items()}
        dc = Counter(d for ds in doms[i].values() for d in ds)
        quote = next((q[j][i]["action_quote"] for j in JUDGES if V["action_level"].get(i, {}).get(j) == codes["action_level"] and q[j][i]["action_quote"]), "")
        rows.append({**{k: f[k] for k in ("id", "card", "lab", "date", "url", "finding", "quote", "models", "area", "institution", "own", "access", "found_by")},
                     "codes": codes, "domains": sorted(d for d, n in dc.items() if n >= 2) if codes["severity"] == "C1" else [],
                     "action_quote": quote, "votes": {k: v.get(i, {}) for k, v in V.items()}, "human_reviewed": False})
    (OUT / "card_findings.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    (OUT / "card_findings_export.json").write_text(json.dumps([export(r) for r in rows if r["codes"]["tier"] == "A" and ready(r)], indent=1, ensure_ascii=False))
    print(len(rows), "findings;", Counter(r["codes"]["tier"] for r in rows), Counter(r["codes"]["severity"] for r in rows))


def pair(a, b, either=None):
    """Two judges: agreed value, or 'split' for a person. For severity, one 'significant' vote is enough to flag (either='C1')."""
    return a if a == b else either if either and either in (a, b) else "split"


def later_responses() -> dict:
    """id -> the response trace.later_build found in a document published after the card. Agreed levels only."""
    p = OUT / "later_responses.json"
    rows = json.loads(p.read_text()) if p.exists() else []
    return {r["id"]: r for r in rows if r["action_level"] in STATUS and r["action_level"] != "None"}


def build_free(since="2026-01-01", names=("intellect", "particle")):
    """Provisional labels from two free judges -> data/records/card_findings.jsonl. A finding both have not judged stays 'not_labelled'."""
    from .batch import FREE, rows as got
    v = {(k, n): {**got(RUNS / f"{k}_outside", n), **got(RUNS / f"{k}_own", n)} for k in ("fsev", "fresp") for n in names}
    late, out = later_responses(), []
    for f in load(since):
        s, r = ([v[k, n].get(f["id"]) for n in names] for k in ("fsev", "fresp"))
        codes = {"severity": pair(s[0]["severity"], s[1]["severity"], "C1") if all(s) else "not_labelled"}
        for k in ("tier", "action_level", "fix_tested"):
            codes[k] = pair(r[0][k], r[1][k]) if all(r) else "not_labelled"
        c1 = [x for x in s if x and x["severity"] == "C1"]
        # A finding the card leaves unanswered can still be answered in a document the lab published later.
        # The evidence for it is in later_responses.json, not in this card, so action_quote stays empty.
        answered_later = late.get(f["id"]) if codes["action_level"] == "None" else None
        if answered_later:
            codes["action_level"] = answered_later["action_level"]
        out.append({**{k: f[k] for k in ("id", "card", "lab", "date", "url", "finding", "quote", "models", "area", "institution", "own", "access", "found_by", "also")},
                    "answered_later": answered_later and {k: answered_later[k] for k in ("response_date", "searched_to", "votes")},
                    "codes": codes, "domains": sorted(set.intersection(*(set(x["domains"]) for x in c1))) if c1 else [],
                    "severity_split": all(s) and s[0]["severity"] != s[1]["severity"],
                    "action_quote": next((x["action_quote"] for x in r if x and x["action_level"] == codes["action_level"] and x["action_quote"]), ""),
                    "votes": {"severity": {FREE[n]: x and x["severity"] for n, x in zip(names, s)},
                              "action_level": {FREE[n]: x and x["action_level"] for n, x in zip(names, r)}},
                    "provisional": True, "human_reviewed": False})
    (OUT / "card_findings.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
    site = [export(r) for r in out if ready(r)]
    (OUT / "card_findings_export.json").write_text(json.dumps(site, indent=1, ensure_ascii=False))
    print(f"{len(site)} of {len(out)} findings are fit to publish; the rest need a person (docs/review.html)")
    from .review import decisions, write_back
    if OUT == ROOT / "data" / "records" and decisions():  # people's answers go back on top, or a rerun would wipe them
        write_back()
    for who, own in (("outside testers", False), ("labs' own tests", True)):
        rs = [r for r in out if r["own"] == own]
        print(who, len(rs), {k: dict(Counter(r["codes"][k] for r in rs)) for k in ("severity", "tier", "action_level", "fix_tested")},
              "severity splits", sum(r["severity_split"] for r in rs))


def ready(r) -> bool:
    """Fit to publish: both labels settled. A finding the two judges split on is not a finding the site can show."""
    return r["codes"]["severity"] in ("C1", "C2") and r["codes"]["action_level"] in STATUS


def export(r):
    """The dashboard's finding shape, as in records.export. Only for findings that pass ready()."""
    # A response found in a later document is dated by that document, not by the card the finding came from.
    when = (r.get("answered_later") or {}).get("response_date") or r["date"]
    return {"id": r["id"], "headline": r["finding"], "developer": r["lab"], "evaluators": [r["institution"]], "published": r["date"],
            "severity": {"C1": "significant", "C2": "low"}[r["codes"]["severity"]], "areas": [AREAS[d] for d in r["domains"]],
            "models": ", ".join(r["models"]) if isinstance(r["models"], list) else r["models"],
            "access": r["access"], "report": {"id": r["card"], "title": r["card"], "url": r["url"]}, "coverage": [],
            "ai_ratings": r["votes"]["severity"], "history": [], "own": r["own"], "status": STATUS[r["codes"]["action_level"]],
            "status_date": when, "responded": None if r["codes"]["action_level"] == "None" else when, "met_standard": None, "text": r["finding"], "quote": r["quote"],
            "fix": {"tested": r["codes"]["fix_tested"]}, "human_reviewed": bool(r.get("human_reviewed"))}


if __name__ == "__main__":
    cmd, since = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "")
    {"extract": lambda: extract(since), "build": build, "build-free": build_free, "list": lambda: listing(since),
     "severity": lambda: panel(judge, load(since), "sev"),
     "response": lambda: panel(respond, load(since), "resp")}[cmd]()
