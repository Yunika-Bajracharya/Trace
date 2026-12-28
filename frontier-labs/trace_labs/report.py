"""Build docs/report.html from the records, so no number on the page is typed by hand twice.

python -m trace_labs.report
"""
import csv
import json
from collections import Counter

from .fetch import ROOT
from .records import FRAMEWORK_DAY

REC = ROOT / "data" / "records"


def data():
    rows = [json.loads(x) for x in (REC / "disclosures.jsonl").read_text().splitlines()]
    s = json.loads((REC / "summary.json").read_text())
    tests = [t for t in json.loads((REC / "outside_tests.json").read_text())["tests"] if not t["evaluator"].startswith("Unnamed")]
    judge = {j["judge"]: j["missed_c1"] for j in json.loads((REC / "backtest.json").read_text())}
    lag = lambda new: sorted(r["days_to_disclose"] for r in rows if r["days_to_disclose"] is not None and (r["discovered"] >= FRAMEWORK_DAY) == new)
    word = {"done": "Made", "planned": "Planned", "not_stated": "Not stated", "lab": "By OpenAI", "person": "A person", "monitor": "Monitoring",
            "review": "Later review", "C1": "Yes", "C2": "No", "split": "Undecided"}
    return {
        "funnel": [[s["reports"], "reports published"], [s["fix"]["done"], "say a fix has been made"],
                   [s["tested"].get("lab", 0), "say OpenAI tested a fix", 1], [s["tested"].get("outside", 0), "say anyone outside checked it", 1]],
        "missing": s["missing_any_own_rule"],
        "gaps": [["Impact outside the company", s["rule_external_impact"]["False"]], ["How severe it was", s["rule_severity"]["False"]],
                 ["When it was found", s["discovery_date_missing"]]],
        "before": lag(False), "after": lag(True), "ext": Counter(t["evaluator"] for t in tests).most_common(),
        "judges": [["Local open model (Qwen 3.5 9B)", judge["qwen3.5-9b"]], ["Small Claude model (Haiku)", judge["claude-haiku (batches of 30)"]],
                   ["Study judge: GPT-5.5", judge["study: GPT-5.5"]], ["Study judge: Sonnet 5", judge["study: Sonnet 5"]],
                   ["Study judge: Gemini 3.1", judge["study: Gemini 3.1"]]],
        "rows": [{"title": r["title"], "url": r["url"], "text": r["summary"], "sev": word[r["codes"]["severity"]], "fix": word[r["codes"]["fix"]],
                  "test": "No" if r["codes"]["tested"] == "not_stated" else word[r["codes"]["tested"]], "by": word[r["codes"]["found_by"]],
                  "out": r["codes"]["reached_outside"] == "yes", "days": r["days_to_disclose"]}
                 for r in sorted(rows, key=lambda r: r["last_updated"], reverse=True)]}


if __name__ == "__main__":
    d = data()
    gold = {r["Finding ID"]: r for r in csv.DictReader((ROOT / "data" / "gold" / "dataset.csv").open())}
    ids = [json.loads(x)["id"] for x in (ROOT / "data" / "gold" / "backtest_120.jsonl").read_text().splitlines()]
    majority = sum(gold[i]["Human"] == "C1" and gold[i]["Severity (C1/C2) majority"].startswith("C2") for i in ids)
    page = (ROOT / "trace_labs" / "report_template.html").read_text()
    (ROOT / "docs" / "report.html").write_text(page.replace("__MAJ__", str(majority)).replace("__DATA__", json.dumps(d, ensure_ascii=False).replace("<", "\\u003c")))
    print({k: v for k, v in d.items() if k != "rows"})
