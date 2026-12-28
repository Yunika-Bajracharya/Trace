"""Have the labs answered old findings since the study closed on 29 Aug 2026?

python -m trace_labs.trace run      three judges read the most relevant passages of each lab's later cards
python -m trace_labs.trace build    majority -> data/records/new_responses.json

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
    """BM25 over ~250-word passages of one lab's cards."""

    def __init__(self, lab):
        self.docs = []
        for c in cards(CUTOFF):
            f = DIR / f"{c['id']}.txt"
            if c["lab"] == lab and f.exists():
                w = f.read_text().split()
                self.docs += [(f"{c['id']}:{i}", " ".join(w[i:i + 300])) for i in range(0, len(w), 250)]
        self.tf = [Counter(words(t)) for _, t in self.docs]
        self.df = Counter(x for t in self.tf for x in t)
        self.avg = sum(sum(t.values()) for t in self.tf) / max(1, len(self.tf))

    def top(self, query, name, k=10):
        q, n = set(words(query)), len(self.docs)
        def score(t):
            L = sum(t.values())
            return sum(math.log(1 + (n - self.df[x] + .5) / (self.df[x] + .5)) * t[x] * 2.2 / (t[x] + 1.2 * (.25 + .75 * L / self.avg)) for x in q if x in t)
        ranked = sorted(range(n), key=lambda i: -score(self.tf[i]))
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
    panel(check, items(), "trace") if sys.argv[1] == "run" else build()
