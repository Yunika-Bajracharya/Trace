"""OpenAI's misalignment reports as judge input, in OpenAI's own words only (no AI-written summary).

python -m trace_labs.reports_in     writes data/private/reports_in.jsonl
"""
import json
import re

from .check_coding import page
from .fetch import ROOT


def item(r: dict) -> dict:
    t = page(r["slug"])
    m = re.search(r"^#+ *\n?(?:Summary|What happened|Overview)[^\n]*\n(.*?)\n#+ ?\n?", t, re.S | re.M)
    assert m and len(m[1]) > 80, (r["slug"], t[:900])
    return {"id": r["id"], "domain": "Alignment", "models": r["evidence"]["rule_model"] or "OpenAI internal model",
            "institution": "OpenAI", "finding": r["title"] + ". " + m[1].strip(), "quote": t}


if __name__ == "__main__":
    rows = [json.loads(x) for x in (ROOT / "data/records/disclosures.jsonl").read_text().splitlines()]
    (ROOT / "data/private/reports_in.jsonl").write_text("".join(json.dumps(item(r)) + "\n" for r in rows))
    print(len(rows))
