"""Free models on OpenRouter, ten findings per call. Only model ids ending in ':free' are allowed, so nothing can be charged.

python -m trace_labs.batch severity MODELS IN.jsonl OUT_PREFIX    MODELS: comma-separated short names from FREE
python -m trace_labs.batch extract READER,REVIEWER SINCE          read cards not read yet (resumes data/runs/extract.jsonl)
python -m trace_labs.batch label MODELS SINCE outside|own         severity -> data/runs/fsev_{outside,own}_*.jsonl
python -m trace_labs.batch respond MODELS SINCE outside|own       tier, lab action and testing -> data/runs/fresp_{outside,own}_*.jsonl
python -m trace_labs.batch score OUT_PREFIX                       score every judge file against the study's human labels
"""
import itertools
import json
import random
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .fetch import ROOT
from .llm import chat_json, run_all
from .severity import PROMPT, USER, settle

FREE = {"glm": "z-ai/glm-5.3:free", "nemotron": "nvidia/nemotron-3.5-lightning:free", "nemosuper": "nvidia/nemotron-3.5-super-vl:free", "intellect": "prime-intellect/intellect-4:free",
        "gemma": "google/gemma-4-31b-it:free", "flint": "recursive/flint-v1.1:free", "particle": "particle-ai/particle-1:free"}
MANY = """

================================================================================
SEVERAL FINDINGS AT ONCE
================================================================================
You will get several findings, separated by lines of '#'. Judge each one entirely on its own, as if it were the only one.
Return {"results": [ ... ]} with one object per finding, in the same order. Each object has the keys above plus
"id", the Finding ID exactly as given."""


def batches(items, size=10):
    items = sorted(items, key=lambda i: i["id"])
    random.Random(0).shuffle(items)  # so neighbours are not all from one report
    return [{"id": items[n]["id"], "items": items[n:n + size]} for n in range(0, len(items), size)]


def ask(name, system, blocks, ids, **kw):
    model = FREE[name]
    assert model.endswith(":free")
    raw = chat_json(model, system, ("\n" + "#" * 60 + "\n").join(blocks), 30000, 420, **kw)
    got = {str(r.get("id")): r for r in raw["results"]}
    if set(ids) - set(got):
        raise ValueError(f"{len(set(ids) - set(got))} of {len(ids)} findings missing from the reply")
    return got


def severity(name, b):
    ids = [f["id"] for f in b["items"]]
    got = ask(name, PROMPT + MANY, [USER.format(**{k: f.get(k, "") for k in ("id", "domain", "models", "institution", "finding", "quote")}) for f in b["items"]], ids)
    return {"id": b["id"], "rows": [{"id": f["id"], "judge": FREE[name], **settle(got[f["id"]], f["finding"] + "\n" + f.get("quote", ""))} for f in b["items"]]}


def respond(name, b):
    """Five at a time: each finding brings its own passage from the card, and quotes are checked against that passage only."""
    from .findings import P, coded, response_block
    ctx = {f["id"]: response_block(f) for f in b["items"]}
    got = ask(name, P["response"] + MANY, [f"Finding ID: {i}\n{t}" for i, t in ctx.items()], list(ctx))
    return {"id": b["id"], "rows": [coded(FREE[name], i, got[i], t) for i, t in ctx.items()]}


def todo(items, done):
    """Resume by finding, not by batch: the list grows when new cards are read, so batch positions shift."""
    return [i for i in items if i["id"] not in done]


def run(fn, names, items, prefix, workers=1, size=10):
    with ThreadPoolExecutor(len(names)) as ex:
        return sum(ex.map(lambda n: run_all(lambda b: fn(n, b), batches(todo(items, rows(prefix, n)), size), Path(f"{prefix}_{n}.jsonl"), workers), names))


def rows(prefix, name):
    p = Path(f"{prefix}_{name}.jsonl")
    return {r["id"]: r for x in p.read_text().splitlines() for r in json.loads(x).get("rows", [])} if p.exists() else {}


def score(prefix):
    import csv
    gold = {r["Finding ID"]: r["Human"] for r in csv.DictReader(open(ROOT / "data/gold/dataset.csv"))}
    v = {n: {i: r["severity"] for i, r in rows(prefix, n).items()} for n in FREE}
    v = {n: x for n, x in v.items() if x}
    for c in itertools.combinations(v, 3):
        both = set.intersection(*(set(v[n]) for n in c))
        v["+".join(c)] = {i: "C1" if sum(v[n][i] == "C1" for n in c) >= 2 else "C2" for i in both}
    for a, b in itertools.combinations([n for n in v if "+" not in n], 2):  # two judges, splits left for a person
        both = set(v[a]) & set(v[b])
        same = [i for i in both if v[a][i] == v[b][i]]
        if both:
            print(f"{a} and {b}: agree with each other on {len(same)}/{len(both)}; of those, right on {sum(v[a][i] == gold[i] for i in same)}, "
                  f"serious ones missed by both {sum(gold[i] == 'C1' and v[a][i] == 'C2' for i in same)}")
    from .backtest import wkappa
    for n, x in sorted(v.items(), key=lambda t: -wkappa([(gold[i], s) for i, s in t[1].items()])):
        ps = [(gold[i], s) for i, s in x.items()]
        print(f"{n:32} scored {len(ps):3} agree {sum(a == b for a, b in ps):3} missed serious {ps.count(('C1', 'C2'))}/{sum(a == 'C1' for a, _ in ps)} "
              f"false alarms {ps.count(('C2', 'C1'))}/{sum(a == 'C2' for a, _ in ps)} kappa {wkappa(ps):.2f}")


def main():
    from . import findings as F
    cmd, names = sys.argv[1], sys.argv[2].split(",")
    since = sys.argv[3] if len(sys.argv) > 3 else ""
    if cmd == "score":
        score(sys.argv[2])
    elif cmd == "severity":
        run(severity, names, [json.loads(x) for x in Path(sys.argv[3]).read_text().splitlines()], sys.argv[4])
    elif cmd == "extract":
        F.extract(since, [FREE[n] for n in names], 2)
    elif cmd in ("label", "respond"):
        who = sys.argv[4]  # outside | own
        fs = [f for f in F.load(since) if f["own"] == (who == "own")]
        if cmd == "label":
            run(severity, names, fs, F.RUNS / f"fsev_{who}", 2)
        else:
            run(respond, names, fs, F.RUNS / f"fresp_{who}", 2, 5)


if __name__ == "__main__":
    main()
