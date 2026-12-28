"""Turn two coders' files into published records.

python -m trace_labs.records dates    save OpenAI's own dates from its index page
python -m trace_labs.records build    write disclosures.jsonl, summary.json and trace_export.json in data/records/
"""
import hashlib
import json
import re
import statistics
import sys
from collections import Counter
from datetime import date

from .agree import FIELDS, flat, load
from .check_coding import page, problems, quotes
from .fetch import ROOT, get
from .text import quote_in

OUT = ROOT / "data" / "records"
INDEX = "https://openai.com/safety-alignment/misalignment-reports/"
FRAMEWORK_DAY = "2026-09-16"  # the day OpenAI published its reporting framework and first six reports
SHARED_FIX = re.compile(r"(Following|[Ii]n response to) (this|these)( and)?( to)? other incidents")
AREAS = {"d1": "Biological and chemical risk", "d2": "Cybersecurity", "d3": "Autonomous action",
         "d4": "Manipulation and influence", "d5": "Deception and misalignment", "d6": "Safeguard bypass",
         "d7": "Evaluation reliability", "d8": "User and societal harm"}  # the dashboard's own area names
STATUS = {"None": "none", "Acknowledged": "ack", "Partial": "partial", "Substantive": "acted"}


def parse_index(html: str) -> list[dict]:
    raw = html.replace('\\"', '"')
    pat = r'"title":"([^"]+)","href":"([^"]+)".{0,900}?"reportDates":(\{.*?\}),"filters":\{.*?"type":\["(\w+)"\]'
    return [{"title": m[1], "slug": m[2].rstrip("/").split("/")[-1], "type": m[4], **json.loads(m[3])}
            for m in re.finditer(pat, raw)]


def days(a: str, b: str) -> int:
    return (date.fromisoformat(b) - date.fromisoformat(a)).days


def settle(slug, a, b, rulings):
    """Agreed values stand. Splits take the written ruling; a split with no ruling stays open for a person."""
    fa, fb = flat(a), flat(b)
    final, open_, src = {}, [], {}
    for f in FIELDS:
        r = rulings.get((slug, f))
        if r:
            final[f], src[f] = r["value"], r["from"]
        elif fa[f] == fb[f]:
            final[f], src[f] = fa[f], "A"
        else:
            final[f] = "split"
            open_.append({"field": f, "coder_a": fa[f], "coder_b": fb[f]})
    return final, open_, src


def panel(slug_ids: dict) -> dict:
    """The study's three judges on OpenAI's own text: majority severity, the domains two of them agree on, one supporting quote."""
    names = ("sonnet5", "gpt55", "gemini31")
    v = {j: {r["id"]: r for r in map(json.loads, (ROOT / f"data/runs/reports_{j}.jsonl").read_text().splitlines()) if "error" not in r} for j in names}
    out = {}
    for slug, i in slug_ids.items():
        rs = {j: v[j][i] for j in names}  # a missing vote is an error, not a silent two-judge result
        c1 = [r for r in rs.values() if r["severity"] == "C1"]
        dom = Counter(d for r in c1 for d in r["domains"])
        sig = len(c1) >= 2
        out[slug] = {"severity": "C1" if sig else "C2", "votes": {j: r["severity"] for j, r in rs.items()},
                     "domains": sorted(d for d, n in dom.items() if n >= 2) if sig else [],
                     "quote": next((r["quote"] for r in c1 if quote_in(r["quote"], page(slug))), "") if sig else ""}
    return out


def rid(slug):
    return "OAI-MR-" + hashlib.sha1(slug.encode()).hexdigest()[:6]


def build():
    a, b = load("A"), load("B")
    pan = panel({s: rid(s) for s in a})
    idx = {r["slug"]: r for r in json.loads((OUT / "openai_index.json").read_text()) if r["type"] == "reports"}
    rul = {(r["slug"], r["field"]): r for r in json.loads((OUT / "adjudication.json").read_text())["rulings"]}
    for slug, o in json.loads((OUT / "date_overrides.json").read_text()).items():  # date given in the text, not the header
        assert quote_in(o["quote"], page(slug)), slug
        idx[slug]["discovered"] = o["discovered"]
    assert set(a) == set(b) == set(idx), "every report on the index must be coded by both coders"
    rows = []
    for slug in sorted(a):
        text = page(slug)
        for r in (a[slug], b[slug]):
            assert not problems(r, text), slug
        final, open_, src = settle(slug, a[slug], b[slug], rul)
        by = {"A": a[slug], "B": b[slug]}
        final["severity"], src["severity"] = pan[slug]["severity"], "A"  # the study's three judges replace the two Claude coders
        open_ = [o for o in open_ if o["field"] != "severity"]
        if len(set(pan[slug]["votes"].values())) > 1:
            open_.append({"field": "severity", **pan[slug]["votes"]})
        ev = {f: dict(quotes(by[src[f]])).get({"rule_severity": "own_rules.severity", "severity": "domains",
              "rule_external_impact": "own_rules.external_impact", "rule_setting": "own_rules.setting",
              "rule_model": "own_rules.model"}.get(f, f), "") for f in src}
        ev["severity"] = pan[slug]["quote"]
        d = idx[slug]
        found, posted = (d.get("discovered") or [None])[0], d.get("firstPosted")
        rows.append({
            "id": rid(slug), "slug": slug, "lab": "OpenAI",
            "title": d["title"], "url": INDEX + slug + "/", "page_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "summary": a[slug]["summary"], "incident": d.get("incidents", []), "discovered": found,
            "discovered_is_latest_possible": bool(d.get("discoveredBy")), "first_posted": posted,
            "last_updated": d.get("lastUpdated"), "days_to_disclose": days(found, posted) if found and posted else None,
            "shared_fix_wording": bool(SHARED_FIX.search(text)), "codes": final,
            "domains": pan[slug]["domains"], "severity_votes": pan[slug]["votes"],
            "evidence": ev, "open_for_human": open_, "human_reviewed": False})
    (OUT / "disclosures.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    s = summary(rows)
    (OUT / "summary.json").write_text(json.dumps(s, indent=1))
    (OUT / "trace_export.json").write_text(json.dumps([export(r) for r in rows], indent=1, ensure_ascii=False))
    check_promises()
    print(json.dumps(s, indent=1))


def summary(rows):
    c = lambda f: dict(Counter(str(r["codes"][f]) for r in rows))
    lag = [r["days_to_disclose"] for r in rows if r["days_to_disclose"] is not None]
    new = [r["days_to_disclose"] for r in rows if r["days_to_disclose"] is not None and r["discovered"] >= FRAMEWORK_DAY]
    return {"reports": len(rows), **{f: c(f) for f in FIELDS},
            "discovery_date_missing": sum(not r["discovered"] for r in rows),
            "shared_fix_wording": sum(r["shared_fix_wording"] for r in rows),
            "missing_any_own_rule": sum(not r["discovered"] or not all(r["codes"]["rule_" + k] is True for k in
                                        ("severity", "external_impact", "setting", "model")) for r in rows),
            "lag_n": len(lag), "lag_median": statistics.median(lag), "lag_min": min(lag), "lag_max": max(lag),
            "lag_median_found_before_framework": statistics.median(
                r["days_to_disclose"] for r in rows if r["days_to_disclose"] is not None and r["discovered"] < FRAMEWORK_DAY),
            "lag_found_after_framework": sorted(new)}


def export(r):
    """One record in the TRACE dashboard's finding shape. `own` is true, so the site keeps it out of the main figures."""
    sev = {"C1": "significant", "C2": "low", "split": None}[r["codes"]["severity"]]
    st = STATUS[r["codes"]["action_level"]]
    return {"id": r["id"], "headline": r["title"], "developer": r["lab"], "evaluators": [r["lab"]],
            "published": r["first_posted"], "severity": sev, "areas": [AREAS[d] for d in r["domains"]],
            "models": r["evidence"]["rule_model"], "access": "Not stated",
            "report": {"id": r["id"], "title": r["title"], "url": r["url"]}, "coverage": [], "ai_ratings": r["severity_votes"],
            "history": [], "own": True, "status": st, "status_date": r["last_updated"], "responded": r["first_posted"],
            "met_standard": None, "text": r["summary"], "quote": r["evidence"]["action_level"],
            "fix": {k: r["codes"][k] for k in ("contained", "fix", "tested")}, "human_reviewed": r["human_reviewed"]}


def check_promises():
    """Every promise and every piece of closing evidence must be on the saved page it is credited to."""
    for p in json.loads((OUT / "promises.json").read_text())["promises"]:
        assert quote_in(p["promise"], page(p["slug"])), p["slug"]
        if p.get("evidence"):
            post = p["evidence_post"]
            src = (ROOT / "data" / "private" / "posts" / f"{post}.txt").read_text() if post else page(p["slug"])
            assert quote_in(p["evidence"], src), p["evidence"]


if __name__ == "__main__":
    if sys.argv[1] == "dates":
        rows = parse_index(get(INDEX, 40)[2].decode("utf-8", "replace"))
        (OUT / "openai_index.json").write_text(json.dumps(rows, indent=1, ensure_ascii=False))
        print(Counter(r["type"] for r in rows))
    else:
        build()
