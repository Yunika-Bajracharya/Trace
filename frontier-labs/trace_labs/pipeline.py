"""One command for one lab: find new cards, read them, label them, write the records.

python -m trace_labs.pipeline OpenAI [SINCE]      SINCE narrows which cards are read; the records always cover CUTOFF on
python -m trace_labs.pipeline OpenAI --dry        say what each step would do, call nothing

Free models only, so nothing can be charged. Every step resumes, so a second run does no new work.
A step that fails is reported and the rest still run. Nothing here is a final label: people decide.
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

from . import findings as F
from .batch import FREE, respond, run as run_free, severity
from .cards import CARDS, DIR, INDEX, fetch_card, find
from .trace import later, later_build

CUTOFF = "2026-01-01"  # Run1 covers 2026; pass a later date to narrow it
NAMES = ("intellect", "particle")


def missing_text(cards):
    return [c for c in cards if not (DIR / f"{c['id']}.txt").exists()]


def download(cards):
    todo = missing_text(cards)
    if todo:
        DIR.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(4) as ex:
            for r in ex.map(fetch_card, todo):
                print("   ", *r, flush=True)
    return missing_text(cards)


def needs_a_person(lab: str) -> dict:
    """What no model can settle: the two judges disagreeing, anything unlabelled, and cards we could not read."""
    out = {"severity_split": [], "unlabelled": [], "action_split": [], "cards_not_read": [c["id"] for c in missing_text(F.cards(CUTOFF, lab))]}
    p = F.OUT / "card_findings.jsonl"
    for r in (map(json.loads, p.read_text().splitlines()) if p.exists() else ()):
        if r["lab"] != lab:
            continue
        if r.get("severity_split"):
            out["severity_split"].append(r["id"])
        if r["codes"]["severity"] == "not_labelled":
            out["unlabelled"].append(r["id"])
        if r["codes"]["tier"] == "split" or r["codes"]["action_level"] == "split":
            out["action_split"].append(r["id"])
    return out


def to_label(lab: str, since: str, who: str) -> list[dict]:
    return [f for f in F.load(since) if f["own"] == (who == "own") and f["lab"] == lab]


# (name, whose findings, output file, judge, batch size). Data, so a test can check each step writes to its own file.
LABEL = [(f"{what}, {who} findings", who, f"{prefix}_{who}", judge, size)
         for who in ("outside", "own")
         for what, prefix, judge, size in (("severity", "fsev", severity, 10), ("tier and lab action", "fresp", respond, 5))]


def run(lab: str, since: str = CUTOFF, names=NAMES, dry: bool = False) -> int:
    """Every step looks up its own input when it starts, so a card found in step 1 is read and labelled in the same run.
    A step returns how many items failed (None or 0 is fine). Returns the number of steps with a problem."""
    def discover():
        find(lab) if lab in INDEX else print(f"   no index for {lab}: cards are added by hand")

    def fetch():
        bad = [c["id"] for c in download(F.cards(since, lab))]
        print("   could not read:", bad or "none")
        return len(bad)

    steps = [("find new cards", discover), ("download card text", fetch),
             ("read cards for findings", lambda: F.extract(since, [FREE[n] for n in names], 2, lab))]
    steps += [(name, lambda w=who, o=out, j=judge, s=size: run_free(j, names, to_label(lab, since, w), F.RUNS / o, 2, s))
              for name, who, out, judge, size in LABEL]
    def records():
        # always the whole scope: a narrower `since` must not drop the other labs out of the shared record
        F.build_free(CUTOFF)

    def responses():
        """Has the lab answered any of these findings in something it published later? Then rebuild, so the
        answer reaches the records and the dashboard export instead of sitting in a file nobody reads."""
        n = later(lab)
        later_build()
        F.build_free(CUTOFF)
        return n

    steps += [("write the records", records), ("search later documents for responses", responses)]

    cards = F.cards(since, lab)
    print(f"{lab}, cards since {since}: {len(cards)} in scope, {len(missing_text(cards))} with no text saved")
    if not dry and not os.environ.get("TRACE_LLM_KEY"):  # without it every call would go to a local model and hang
        raise SystemExit("No OpenRouter key. Run: set -a; . ./.env; set +a")
    problems = {}
    for i, (name, fn) in enumerate(steps, 1):
        print(f"\n[{i}/{len(steps)}] {name}", flush=True)
        if dry:
            continue
        try:
            n = fn()
            if n:
                problems[name] = f"{n} failed, run again to retry them"
        except (Exception, SystemExit) as e:  # a step that fails must not stop the others
            problems[name] = repr(e)[:200]
        if name in problems:
            print("   PROBLEM:", problems[name], flush=True)
    if dry:
        return 0
    left = needs_a_person(lab)
    print(f"\n{lab}: problems: {problems or 'none'}")
    print("needs a person:", ", ".join(f"{len(v)} {k.replace('_', ' ')}" for k, v in left.items()))
    (F.OUT / f"needs_a_person_{lab.replace(' ', '_').lower()}.json").write_text(json.dumps(left, indent=1) + "\n")
    return len(problems)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    # a red exit code, so a scheduled run that half-worked does not look fine
    sys.exit(1 if run(args[0], args[1] if len(args) > 1 else CUTOFF, dry="--dry" in sys.argv) else 0)
