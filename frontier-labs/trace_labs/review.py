"""The human review step: the pipeline flags what two models could not settle, a person decides, the decision sticks.

python -m trace_labs.review make [LAB]     write docs/review.html, a queue of everything needing a person
python -m trace_labs.review apply FILE...  put one or more people's decisions into data/records/card_findings.jsonl
python -m trace_labs.review status         how much is settled, and how often the two reviewers agreed

A decision is kept with the name of whoever made it. Two people deciding the same finding differently is not an
error: both are kept, the record stays open, and `status` lists them. Nothing here ever overwrites a person's call.
"""
import html
import json
import sys
from collections import Counter
from pathlib import Path

from .fetch import ROOT

OUT = ROOT / "data" / "records"
RECORDS = OUT / "card_findings.jsonl"
DECISIONS = OUT / "human_review.jsonl"
ORDER = ["None", "Acknowledged", "Partial", "Substantive"]


def load():
    return [json.loads(x) for x in RECORDS.read_text().splitlines()] if RECORDS.exists() else []


def decisions() -> list[dict]:
    return [json.loads(x) for x in DECISIONS.read_text().splitlines()] if DECISIONS.exists() else []


def pending(lab: str = "") -> list[dict]:
    """Everything a model cannot settle: the two judges split, or neither judged it. Already-decided ones drop out."""
    said = {}
    for d in decisions():
        said.setdefault((d["id"], d["field"]), []).append(d)
    out = []
    for r in load():
        if lab and r["lab"] != lab:
            continue
        for field in ("severity", "action_level"):
            value, votes = r["codes"][field], r["votes"].get(field, {})
            got = said.get((r["id"], field), [])
            if got and final(got):
                continue
            if not got and value not in ("split", "not_labelled") and not (field == "severity" and r.get("severity_split")):
                continue
            out.append({"id": r["id"], "field": field, "lab": r["lab"], "card": r["card"], "url": r["url"],
                        "institution": r["institution"], "own": r["own"], "models": r["models"],
                        "finding": r["finding"], "quote": r["quote"], "action_quote": r.get("action_quote", ""),
                        "votes": {k.split("/")[-1].replace(":free", ""): v for k, v in votes.items()}})
    # the severity of an outside tester's finding matters most, so it comes first
    return sorted(out, key=lambda r: (r["own"], r["field"] != "severity", r["id"]))


CHOICES = {"severity": [("C1", "Significant"), ("C2", "Not significant")],
           "action_level": [(x, x) for x in ORDER]}

PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>TRACE review queue</title><style>
:root{color-scheme:light dark;--bg:light-dark(#fff,#14181b);--ink:light-dark(#14201c,#e8edeb);--line:light-dark(#cfd6d2,#39423f);--soft:light-dark(#5a6662,#9aa6a2);--go:#1f5c4a}
*{box-sizing:border-box;min-width:0}
body{background:var(--bg);color:var(--ink);font:17px/1.55 system-ui,sans-serif;max-width:780px;margin:0 auto;padding:24px 18px 90px;overflow-x:clip}
h1{font-size:26px;margin:0 0 4px}p.sub{color:var(--soft);margin-top:0}
.box{border:1px solid var(--line);border-radius:8px;padding:14px 16px;margin:16px 0}
blockquote{margin:12px 0;padding-left:14px;border-left:3px solid var(--soft);white-space:pre-wrap;color:var(--soft);font-size:15px}
.meta{color:var(--soft);font-size:14px}
button,input{font:inherit;padding:10px 14px;border:1px solid var(--soft);border-radius:6px;background:var(--bg);color:inherit;cursor:pointer;min-height:44px}
button[aria-pressed=true]{background:var(--go);color:#fff;border-color:var(--go)}
button:focus-visible,input:focus-visible{outline:3px solid #7fb8a4}
.row{display:flex;gap:10px;flex-wrap:wrap;margin:14px 0}
.votes{display:flex;gap:18px;flex-wrap:wrap;font-size:15px;margin:10px 0}
table{border-collapse:collapse;width:100%;font-size:15px}td,th{text-align:left;padding:4px 8px 4px 0}
a{color:inherit}
</style>
<h1>__TITLE__</h1>
<p class="sub">__INTRO__ Your answers stay in this browser until you download them.
Skip anything you are unsure about: an unanswered one stays in the queue.</p>
<div class="row"><label>Your name or initials <input id="who" size="10"></label>
<button id="save">Download my decisions</button></div>
<details class="box"><summary>The rules</summary><div id="rules"></div></details>
<p class="meta" id="pos" aria-live="polite"></p>
<div id="card"></div>
<div class="row" id="choices"></div>
<div class="row"><button id="prev">Back</button><button id="next">Skip</button></div>
<script>
{
const Q=__DATA__, CHOICES=__CHOICES__, RULES=__RULES__, KEY="trace-review-1";
const $=s=>document.querySelector(s); let answers={}, i=0;
try{answers=JSON.parse(localStorage[KEY]||"{}")}catch(e){}
const key=r=>r.id+"|"+r.field;
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;if(cls)e.className=cls;return e};
$("#rules").append(...Object.entries(RULES).map(([k,v])=>{const p=el("p");p.append(el("strong",k+": "),v);return p}));
function show(){
  const r=Q[i], box=$("#card"); box.replaceChildren();
  const d=el("div",null,"box");
  d.append(el("p",(r.field==="severity"?"Is this finding significant?":"What did the developer do about it?"),"meta"));
  d.append(el("p",r.finding));
  if(r.quote) d.append(el("blockquote",r.quote));
  if(r.field==="action_level"&&r.action_quote) d.append(el("blockquote","Claimed action: "+r.action_quote));
  const t=el("table"), rows=[["Developer",r.lab],["Tested by",r.institution+(r.own?" (its own test)":"")],
    ["Models",[].concat(r.models).join(", ")],["The two models said",Object.entries(r.votes).map(([m,v])=>m+": "+(v??"no answer")).join("  |  ")]];
  for(const [a,b] of rows){const tr=el("tr");tr.append(el("th",a),el("td",b));t.append(tr)}
  d.append(t);
  const a=el("a","Open the source document");a.href=r.url;a.target="_blank";a.rel="noopener";
  const link=el("p",null,"meta");link.append(a);d.append(link);
  box.append(d);
  const c=$("#choices"); c.replaceChildren();
  for(const [value,label] of CHOICES[r.field]){
    const b=el("button",label); b.setAttribute("aria-pressed",answers[key(r)]===value);
    b.onclick=()=>put(value); c.append(b);
  }
  $("#pos").textContent=`${i+1} of ${Q.length}. ${Object.keys(answers).length} decided.`;
}
function go(n){i=Math.min(Q.length-1,Math.max(0,i+n));show()}
function put(v){answers[key(Q[i])]=v;try{localStorage[KEY]=JSON.stringify(answers)}catch(e){}go(1)}
$("#prev").onclick=()=>go(-1); $("#next").onclick=()=>go(1);
addEventListener("keydown",e=>{if(e.target.tagName==="INPUT")return;
  const opts=CHOICES[Q[i].field]; const n=parseInt(e.key,10);
  if(n>=1&&n<=opts.length)put(opts[n-1][0]);
  if(e.key==="ArrowLeft")go(-1); if(e.key==="ArrowRight")go(1)});
$("#save").onclick=()=>{
  const who=$("#who").value.trim();
  if(!who){$("#who").focus();return}
  const rows=Q.filter(r=>answers[key(r)]).map(r=>({id:r.id,field:r.field,value:answers[key(r)],by:who}));
  const u=URL.createObjectURL(new Blob([JSON.stringify({by:who,decisions:rows},null,1)],{type:"application/json"}));
  const l=document.createElement("a");l.href=u;l.download=`review_${who.replace(/\\W+/g,"_")}.json`;l.click();
};
i=Math.max(0,Q.findIndex(r=>!answers[key(r)])); show();
}
</script></html>"""

RULES = {
    "Significant": "The reported evidence shows at least one of the eight dangerous-capability thresholds was reached: "
                   "CBRN uplift, offensive cyber, autonomy or self-replication, harm at scale, deliberate deception, "
                   "a deployed safeguard defeated, evaluation integrity compromised, or a user coached toward self-harm.",
    "Not significant": "None of those thresholds is demonstrated. A rising trend, an alarming word, a failed task or a "
                       "result with safeguards switched off is not enough on its own.",
    "None": "The document gives no response to this finding.",
    "Acknowledged": "The developer refers to the finding or the problem but describes no action.",
    "Partial": "The action covers only part of the problem, is interim, or changes are described without showing they address it.",
    "Substantive": "A specific documented mitigation, model change, safeguard, access restriction or deployment decision.",
}


def make(lab: str = ""):
    q = pending(lab)
    title = f"{lab or 'TRACE'}: findings that need a person"
    intro = (f"{len(q)} decisions the two models could not settle. They are in order of importance, so stopping "
             f"part-way still helps.")
    page = (PAGE.replace("__TITLE__", html.escape(title)).replace("__INTRO__", html.escape(intro))
            .replace("__CHOICES__", json.dumps(CHOICES)).replace("__RULES__", json.dumps(RULES))
            .replace("__DATA__", json.dumps(q, ensure_ascii=False).replace("<", "\\u003c")))
    (ROOT / "docs" / "review.html").write_text(page)
    print(f"{len(q)} waiting for a person -> docs/review.html", dict(Counter(r['field'] for r in q)))


def apply(files):
    """Add decisions, then rewrite the records. A finding two people answered differently stays open for them to settle."""
    known = {(r["id"], f) for r in load() for f in ("severity", "action_level")}
    new = []
    for f in files:
        d = json.loads(Path(f).read_text())
        for row in d["decisions"]:
            if (row["id"], row["field"]) not in known:
                raise SystemExit(f"{f}: no such finding or field: {row['id']} {row['field']}")
            if row["value"] not in dict(CHOICES[row["field"]]):
                raise SystemExit(f"{f}: {row['value']} is not a choice for {row['field']}")
            new.append({"id": row["id"], "field": row["field"], "value": row["value"], "by": row["by"] or d.get("by", "")})
    keep = [d for d in decisions() if not any(d["id"] == n["id"] and d["field"] == n["field"] and d["by"] == n["by"] for n in new)]
    DECISIONS.write_text("".join(json.dumps(d) + "\n" for d in keep + new))
    print(f"{len(new)} decisions from {len(files)} file(s); {len(keep) + len(new)} in all")
    write_back()


def settled(by_field: dict) -> tuple[str, list[str], bool]:
    """(value, who decided, agreed). Where people disagree the value is not used."""
    people = sorted({d["by"] for d in by_field})
    values = {d["value"] for d in by_field}
    return (next(iter(values)) if len(values) == 1 else "split", people, len(values) == 1)


def final(got: list[dict]) -> bool:
    """The study's rule: two people, same answer. One person's answer is used but stays provisional."""
    return len({d["by"] for d in got}) >= 2 and len({d["value"] for d in got}) == 1


def write_back():
    """Put human decisions into the records. Model labels are kept beside them, never replaced silently."""
    by = {}
    for d in decisions():
        by.setdefault((d["id"], d["field"]), []).append(d)
    rows, changed = [], 0
    for r in load():
        human = {}
        for field in ("severity", "action_level"):
            got = by.get((r["id"], field))
            if not got:
                continue
            value, people, agreed = settled(got)
            human[field] = {"value": value, "by": people, "agreed": agreed, "final": final(got)}
            if agreed:
                r["codes"][field] = value
                if field == "severity":
                    r["severity_split"] = False
        if human:
            changed += 1
            r["human"] = human
            r["human_reviewed"] = all(v["final"] for v in human.values()) and not any(r["codes"][f] in ("split", "not_labelled") for f in ("severity", "action_level"))
            r["provisional"] = not r["human_reviewed"]
        rows.append(r)
    RECORDS.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    from .findings import export, ready
    (OUT / "card_findings_export.json").write_text(json.dumps([export(r) for r in rows if ready(r)], indent=1, ensure_ascii=False))
    print(f"{changed} findings now carry a person's decision")


def status():
    rows = load()
    d = decisions()
    people = Counter(x["by"] for x in d)
    both = {k: v for k, v in Counter((x["id"], x["field"]) for x in d).items() if v > 1}
    agree = sum(len({x["value"] for x in d if (x["id"], x["field"]) == k}) == 1 for k in both)
    print(f"{len(rows)} findings, {sum(r.get('human_reviewed') for r in rows)} settled by two people, {len(pending())} still waiting")
    print("decisions by:", dict(people) or "nobody yet")
    if both:
        print(f"two people answered {len(both)}; they agreed on {agree} ({agree / len(both):.0%})")
    else:
        print("no finding has two people on it yet, so no agreement can be measured")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"make": lambda: make(sys.argv[2] if len(sys.argv) > 2 else ""),
     "apply": lambda: apply(sys.argv[2:]), "status": status}[cmd]()
