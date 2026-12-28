"""Check a coder's file: allowed values, no missing report, and every quote really on the page.

python -m trace_labs.check_coding FILE.json
"""
import json
import sys
from pathlib import Path

from .fetch import STORE
from .text import quote_in

P = "openai-com-safety-alignment-misalignment-reports-"
VALUES = {"tier": {"A", "B", "C"}, "action_level": {"None", "Acknowledged", "Partial", "Substantive"},
          "contained": {"done", "planned", "not_stated"}, "fix": {"done", "planned", "not_stated"},
          "tested": {"outside", "lab", "not_stated"},
          "found_by": {"person", "monitor", "review", "outsider", "not_stated"},
          "reached_outside": {"yes", "no", "not_stated"}}
NO_QUOTE = {"not_stated", "None"}
RULES = ("severity", "external_impact", "setting", "model")


def page(slug: str) -> str:
    return sorted((STORE / (P + slug)).glob("*.txt"))[-1].read_text()


def quotes(r: dict):
    """(field, quote) for every value that needs one."""
    if r["domains"]:
        yield "domains", r["domains_quote"]
    for f in VALUES:
        if f != "tier" and r[f] not in NO_QUOTE:
            yield f, r["action_quote" if f == "action_level" else f + "_quote"]
    for i, c in enumerate(r["commitments"]):
        yield f"commitments[{i}]", c["quote"]
    for k in RULES:
        if r["own_rules"][k]["stated"]:
            yield "own_rules." + k, r["own_rules"][k]["quote"]


def problems(r: dict, source: str) -> list[str]:
    bad = [f"{f}={r[f]!r} not allowed" for f, ok in VALUES.items() if r[f] not in ok]
    bad += [f"bad domain {d}" for d in r["domains"] if d not in {f"d{i}" for i in range(1, 9)}]
    return bad + [f"{f}: quote not on page: {q[:80]!r}" for f, q in quotes(r) if not quote_in(q, source)]


def main():
    rows = json.loads(Path(sys.argv[1]).read_text())
    n = 0
    for r in rows:
        for p in problems(r, page(r["slug"])):
            n += 1
            print(f"{r['slug'][:50]}: {p}")
    print(f"{len(rows)} reports, {sum(len(list(quotes(r))) for r in rows)} quotes, {n} problems")
    sys.exit(bool(n))


if __name__ == "__main__":
    main()
