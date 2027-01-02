"""The models we track, and whether each is above the 10^25 FLOPs line in Kunal's Run1 note.

python -m trace_labs.models build    write config/models.json from Epoch AI's public model table

Training compute is almost never published by the labs, so most rows say "unknown". Epoch's own confidence
("Confident", "Likely", "Speculative", "Unknown") is kept with every figure. Nothing here is estimated by us.
"""
import csv
import io
import json
import sys

from .cards import CARDS, DIR
from .fetch import ROOT, get

SOURCE = "https://epoch.ai/data/all_ai_models.csv"
CACHE = ROOT / "data" / "private" / "epoch_models.csv"
OUT = ROOT / "config" / "models.json"
SINCE = "2026-01-01"
# our lab name -> the name Epoch uses
LABS = {"OpenAI": "OpenAI", "Anthropic": "Anthropic", "Google DeepMind": "Google DeepMind", "Meta": "Meta AI", "SpaceXAI": "xAI"}
LINE = 1e25


def table() -> list[dict]:
    if not CACHE.exists():
        outcome, status, body = get(SOURCE, 120)
        if outcome != "ok":
            raise SystemExit(f"Epoch table not readable: {outcome} {status}")
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_bytes(body)
    return list(csv.DictReader(io.StringIO(CACHE.read_text())))


def over_line(flop: str):
    """True, False, or "unknown" when no public figure exists. Never a guess of ours."""
    try:
        return float(flop) >= LINE
    except ValueError:
        return "unknown"


def card_for(name: str, cards: list[dict]) -> str:
    """The earliest in-scope card whose saved text names this model (not always that model's own card), or "". Card text stays local; only the id is written."""
    for c in sorted(cards, key=lambda c: c["date"]):
        f = DIR / f"{c['id']}.txt"
        if f.exists() and name.lower() in f.read_text().lower():
            return c["id"]
    return ""


def build():
    cards = [c for c in json.loads(CARDS.read_text()) if c.get("scope", "frontier") == "frontier"]
    by_lab = {lab: [c for c in cards if c["lab"] == lab] for lab in LABS}
    rows = []
    for r in table():
        lab = next((our for our, theirs in LABS.items() if r["Organization"] == theirs), "")
        if not lab or r["Publication date"] < SINCE:
            continue
        rows.append({"model": r["Model"], "lab": lab, "country": r["Country (of organization)"],
                     "released": r["Publication date"], "compute_flop": r["Training compute (FLOP)"] or "",
                     "compute_confidence": r["Confidence"] if r["Training compute (FLOP)"] else "not published",
                     "over_1e25": over_line(r["Training compute (FLOP)"]), "named_in_card": card_for(r["Model"], by_lab[lab]),
                     "source": SOURCE})
    rows.sort(key=lambda r: (r["lab"], r["released"]))
    OUT.write_text(json.dumps({"_note": f"Models from the five Run1 labs released since {SINCE}. over_1e25 is 'unknown' unless a "
                                        f"public training-compute figure exists; we do not estimate it.", "models": rows}, indent=1) + "\n")
    known = [r for r in rows if r["over_1e25"] != "unknown"]
    print(f"{len(rows)} models, {len(known)} with a public compute figure, {sum(r['over_1e25'] is True for r in rows)} above 10^25, "
          f"{sum(bool(r['named_in_card']) for r in rows)} named in a card we have")
    for lab in LABS:
        n = [r for r in rows if r["lab"] == lab]
        print(f"  {lab:16} {len(n):3} models, {sum(bool(r['named_in_card']) for r in n):3} in a card, {sum(r['over_1e25'] is True for r in n):2} above the line")


if __name__ == "__main__":
    {"build": build}[sys.argv[1]]()
