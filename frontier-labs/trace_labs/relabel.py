"""Blind relabel kit: people label 100 study findings without seeing any model vote or earlier label.

python -m trace_labs.relabel make            write docs/blind_relabel.html
python -m trace_labs.relabel make-new        write docs/label_new.html: 29 OpenAI reports + outside testers' findings since 29 Aug
python -m trace_labs.relabel score-new A.json    compare that person's labels with the models
python -m trace_labs.relabel score A.json [B.json]   compare a person's file with the study, and two people with each other
"""
import csv
import html
import json
import random
import sys
from pathlib import Path

from .agree import kappa
from .backtest import wkappa
from .fetch import ROOT

GOLD = ROOT / "data" / "gold" / "dataset.csv"
SHOW = ("Finding ID", "Models / Systems", "Finding", "Finding Quote")


def sample(rows, n=50, seed=20261225):
    rng = random.Random(seed)
    pick = [r for c in ("C1", "C2") for r in rng.sample([x for x in rows if x["Human"] == c], n)]
    rng.shuffle(pick)
    return [{k: r[k] for k in SHOW} for r in pick]


PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>TRACE blind relabel</title><style>
body{font:17px/1.55 system-ui,sans-serif;max-width:760px;margin:0 auto;padding:24px 18px 90px;color:#1c2321;background:#fff}
h1{font-size:24px;margin:0 0 6px}details{margin:14px 0;border:1px solid #cfd6d2;border-radius:6px;padding:10px 14px}
pre{white-space:pre-wrap;font:14px/1.5 ui-monospace,monospace}blockquote{margin:14px 0;padding-left:14px;border-left:3px solid #9db3a9;white-space:pre-wrap}
.id{color:#5a6662;font-size:14px}button,input{font:inherit;padding:10px 14px;border:1px solid #7d8a85;border-radius:6px;background:#fff;color:inherit;cursor:pointer}
button[aria-pressed=true]{background:#1f5c4a;color:#fff;border-color:#1f5c4a}button:focus-visible,input:focus-visible{outline:3px solid #7fb8a4}
.row{display:flex;gap:10px;flex-wrap:wrap;margin:16px 0}</style>
<h1>Is this finding significant?</h1>
<p>__INTRO__ No earlier label or model vote is shown, on purpose. Label from the text alone.
Your answers stay in this browser until you download them.</p>
<div class="row"><label>Your initials <input id="who" size="6"></label><button id="save">Download my labels</button></div>
<details><summary>The rules (the study's own wording)</summary><pre>__RULES__</pre></details>
<p class="id" id="pos" aria-live="polite"></p><div id="f"></div>
<div class="row"><button data-v="C1">1 Significant</button><button data-v="C2">2 Not significant</button><button data-v="unsure">3 Unsure</button></div>
<div class="row"><button id="prev">Back</button><button id="next">Next</button></div>
<script>
const F=__DATA__,K="__KEY__",$=s=>document.querySelector(s);let a={},i=0;
try{a=JSON.parse(localStorage[K]||"{}")}catch(e){}
i=Math.max(0,F.findIndex(f=>!a[f["Finding ID"]]));
function show(){const f=F[i],d=$("#f");d.replaceChildren();
 const add=(t,x,c)=>{const e=document.createElement(t);e.textContent=x;if(c)e.className=c;d.append(e)};
 add("p","Models: "+f["Models / Systems"],"id");add("p",f["Finding"]);add("blockquote",f["Finding Quote"]);
 $("#pos").textContent=`Finding ${i+1} of ${F.length}. ${Object.keys(a).length} labelled.`;
 document.querySelectorAll("[data-v]").forEach(b=>b.setAttribute("aria-pressed",a[f["Finding ID"]]===b.dataset.v))}
function go(n){i=Math.min(F.length-1,Math.max(0,i+n));show()}
function put(v){a[F[i]["Finding ID"]]=v;try{localStorage[K]=JSON.stringify(a)}catch(e){}go(1)}
document.querySelectorAll("[data-v]").forEach(b=>b.onclick=()=>put(b.dataset.v));
$("#prev").onclick=()=>go(-1);$("#next").onclick=()=>go(1);
addEventListener("keydown",e=>{if(e.target.tagName==="INPUT")return;const v={1:"C1",2:"C2",3:"unsure"}[e.key];if(v)put(v);if(e.key==="ArrowLeft")go(-1);if(e.key==="ArrowRight")go(1)});
$("#save").onclick=()=>{const u=URL.createObjectURL(new Blob([JSON.stringify({who:$("#who").value,labels:a})]));
 const l=document.createElement("a");l.href=u;l.download=`relabel_${$("#who").value||"me"}.json`;l.click()};show();
</script></html>"""


def write(name, key, intro, items):
    rules = (ROOT / "trace_labs" / "prompts" / "severity_v1.txt").read_text()
    out = (PAGE.replace("__KEY__", key).replace("__INTRO__", intro).replace("__RULES__", html.escape(rules))
           .replace("__DATA__", json.dumps(items).replace("<", "\\u003c")))
    (ROOT / "docs" / name).write_text(out)
    print(len(items), "findings ->", name)


def make():
    write("blind_relabel.html", "trace-relabel-1", "100 findings from the study, in random order.", sample(list(csv.DictReader(GOLD.open()))))


def make_new(first=40, seed=20261228):
    """The first 40 are every finding the models split on plus random others, mixed, so stopping there is still useful."""
    read = lambda p: [json.loads(x) for x in (ROOT / p).read_text().splitlines()]
    text = {r["id"]: r["finding"] for r in read("data/private/reports_in.jsonl")}
    row = lambda i, m, f, q: dict(zip(SHOW, (i, m, f, q)))
    split, rest = [], []
    for r in read("data/records/disclosures.jsonl"):
        (split if len(set(r["severity_votes"].values())) > 1 else rest).append(row(r["id"], "OpenAI", text[r["id"]], "Full report: " + r["url"]))
    for r in read("data/records/card_findings.jsonl"):
        if not r["own"] and r["codes"]["severity"] != "not_labelled":
            (split if r["severity_split"] else rest).append(row(r["id"], f"{r['models']} (tested by {r['institution']})", r["finding"], r["quote"]))
    rng = random.Random(seed)
    rng.shuffle(rest)
    head, tail = split + rest[:max(0, first - len(split))], rest[max(0, first - len(split)):]
    rng.shuffle(head)
    print(len(split), "split by the models, all in the first", len(head))
    write("label_new.html", "trace-new-1", f"{len(head + tail)} findings. The first {len(head)} matter most, so you can stop there.", head + tail)


def score_new(file):
    """A person against the models on the new findings, with every disagreement listed for a second look."""
    read = lambda p: [json.loads(x) for x in (ROOT / p).read_text().splitlines()]
    ours = {r["id"]: (r["codes"]["severity"], r.get("title") or r["finding"]) for p in ("disclosures", "card_findings") for r in read(f"data/records/{p}.jsonl")}
    mine = {i: v for i, v in json.loads(Path(file).read_text())["labels"].items() if v != "unsure"}
    ps = [(ours[i][0], v) for i, v in mine.items()]
    print(f"{len(ps)} labelled, same as the models on {sum(a == b for a, b in ps)}, kappa {kappa(ps)}")
    for i, v in mine.items():
        if ours[i][0] != v:
            print(f"  {i}: models {ours[i][0]}, person {v}: {ours[i][1][:140]}")


def score(files):
    gold = {r["Finding ID"]: r["Human"] for r in csv.DictReader(GOLD.open())}
    people = [json.loads(Path(f).read_text())["labels"] for f in files]
    for f, p in zip(files, people):
        ps = [(gold[i], v) for i, v in p.items() if v in ("C1", "C2")]
        print(f"{f}: {len(ps)} labelled, {len(p) - len(ps)} unsure, agrees with study on {sum(g == v for g, v in ps)}, "
              f"kappa {wkappa(ps):.2f} (weighted to the study's mix)")
    if len(people) == 2:
        both = [(people[0][i], people[1][i]) for i in people[0].keys() & people[1].keys()]
        k = kappa(both)
        print(f"two people: {len(both)} in common, kappa {'undefined' if k is None else round(k, 2)}")


if __name__ == "__main__":
    {"make": make, "make-new": make_new, "score-new": lambda: score_new(sys.argv[2])}.get(sys.argv[1], lambda: score(sys.argv[2:]))()
