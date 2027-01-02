"""System cards and safety reports: who outside the lab tested the model?

python -m trace_labs.cards find LAB   look for cards the lab has published that config/cards.json is missing
python -m trace_labs.cards get        download the cards in config/cards.json (kept local)
python -m trace_labs.cards mentions   find named outside evaluators, with the passage, for a reader to classify
python -m trace_labs.cards publish    check the readers' quotes and write data/records/outside_tests.json
"""
import html
import json
import re
import sys
from concurrent.futures import ProcessPoolExecutor

from .fetch import ROOT, get
from .text import html_to_text, main_content, pdf_to_text, quote_in

CARDS = ROOT / "config" / "cards.json"
DIR = ROOT / "data" / "private" / "cards"


# Where each lab lists its own cards, with the title and date it gives them. Run1 starts at 2026.
INDEX = {"OpenAI": {"url": "https://deploymentsafety.openai.com/", "base": "https://deploymentsafety.openai.com/",
                    "row": r'"title":\[0,"([^"]+)"\],"date":\[0,"(\d{4}-\d\d-\d\d)"\],"href":\[0,"/([a-z0-9-]+)"\]'}}
SINCE = "2026-01-01"
# Images, sound, voice and classifier cards: listed so coverage can be checked, left out of the frontier text and agent scope.
PRODUCT = re.compile(r"(?i)image|sound|video|sora|voice|live|dots|csam|transcribe|realtime")


def find(lab: str, write: bool = True) -> list[dict]:
    """The lab's own index against config/cards.json. New cards are added unread; scope is a guess for a person to confirm."""
    cfg = INDEX[lab]
    outcome, status, body = get(cfg["url"], 60)
    if outcome != "ok":
        raise SystemExit(f"{lab} index not readable: {outcome} {status}")
    rows = re.findall(cfg["row"], html.unescape(body.decode("utf-8", "replace")))
    if not rows:
        raise SystemExit(f"{lab} index gave no cards: the page layout has changed")
    cards = json.loads(CARDS.read_text())
    have = {c["url"].rstrip("/") for c in cards}
    new = [{"id": slug, "lab": lab, "date": date, "url": cfg["base"] + slug + "/", "title": title,
            "scope": "product" if PRODUCT.search(slug) else "frontier"}
           for title, date, slug in rows if cfg["base"] + slug not in have and date >= SINCE]
    print(f"{lab}: {len(rows)} cards listed, {len(new)} not in config/cards.json")
    for c in sorted(new, key=lambda c: c["date"]):
        print(f"  {c['date']}  {c['scope']:8} {c['id']}")
    if new and write:
        CARDS.write_text(json.dumps(cards + sorted(new, key=lambda c: c["date"]), indent=1) + "\n")
    return new


def fetch_card(c):
    f = DIR / f"{c['id']}.txt"
    if f.exists():
        return c["id"], "have", len(f.read_text().split())
    outcome, status, body = get(c["url"], 90)
    if outcome != "ok":
        return c["id"], outcome, status
    if body[:4] == b"%PDF":
        pdf = f.with_suffix(".pdf")
        pdf.write_bytes(body)
        t = pdf_to_text(pdf)
    else:
        t = main_content(html_to_text(body.decode("utf-8", "replace")))
    f.write_text(t)
    return c["id"], "ok", len(t.split())


# Names only; the passage decides whether they tested the model. Seeded from the study's evaluator list.
NAMES = json.loads((ROOT / "config" / "evaluators.json").read_text()) if (ROOT / "config" / "evaluators.json").exists() else {}


def passages(text: str, pattern: str, width: int = 350):
    """Passages around each mention, overlapping ones merged."""
    spans = []
    for m in re.finditer(pattern, text):
        s, e = max(0, m.start() - width), min(len(text), m.end() + width)
        if spans and s <= spans[-1][1]:
            spans[-1][1] = e
        else:
            spans.append([s, e])
    return [" ".join(text[s:e].split()) for s, e in spans]


def mentions():
    out = []
    for c in json.loads(CARDS.read_text()):
        f = DIR / f"{c['id']}.txt"
        if f.exists():
            t = f.read_text()
            for name, pat in NAMES.items():
                ps = passages(t, pat)
                if ps:
                    out.append({"card": c["id"], "lab": c["lab"], "date": c["date"], "evaluator": name, "passages": ps})
    return out


def publish():
    cards = {c["id"]: c for c in json.loads(CARDS.read_text())}
    rows, read = [], set()
    for f in sorted((ROOT / "data" / "runs").glob("ext_*.json")):
        for r in json.loads(f.read_text()):
            c = cards[r["card"]]
            read.add(c["lab"])
            assert quote_in(r["quote"], (DIR / f"{r['card']}.txt").read_text()), (r["card"], r["evaluator"])
            if r["role"] == "tested":
                rows.append({"lab": c["lab"], "date": c["date"], "url": c["url"], **r, "human_reviewed": False})
    out = {"cards_read": sum(c["lab"] in read for c in cards.values()),
           "cards_not_read": [c["id"] for c in cards.values() if c["lab"] not in read], "tests": rows}
    (ROOT / "data" / "records" / "outside_tests.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    named = [r for r in rows if not r["evaluator"].startswith("Unnamed")]
    print(out["cards_read"], "cards read,", len(named), "tests by", len({r["evaluator"] for r in named}), "named organisations;",
          "not read:", out["cards_not_read"])


if __name__ == "__main__":
    DIR.mkdir(parents=True, exist_ok=True)
    if sys.argv[1] == "find":
        find(sys.argv[2])
    elif sys.argv[1] == "get":
        with ProcessPoolExecutor(6) as ex:
            for r in ex.map(fetch_card, json.loads(CARDS.read_text())):
                print(*r, flush=True)
    elif sys.argv[1] == "publish":
        publish()
    else:
        rows = mentions()
        (ROOT / "data" / "private" / "card_mentions.json").write_text(json.dumps(rows, indent=1))
        for r in rows:
            print(r["card"], "|", r["evaluator"], "|", len(r["passages"]))
