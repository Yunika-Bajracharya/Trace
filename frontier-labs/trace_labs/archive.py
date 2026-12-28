"""Revision history from the Internet Archive: fetch archived copies and compare the wording.

python -m trace_labs.archive list            save the list of archived copies
python -m trace_labs.archive get [first|all] [slug-part]  download copies (earliest of each, or all)
python -m trace_labs.archive compare         write data/records/revisions.jsonl
"""
import difflib
import json
import re
import sys
import time
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

from .fetch import ROOT, UA, decoded, doc_id, latest
from .text import html_to_text, main_content, norm

PREFIX = "openai.com/safety-alignment/misalignment-reports/"
DIR = ROOT / "data" / "private" / "archive"
LIST = ROOT / "data" / "records" / "archive_copies.json"


def _get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=40) as r:
                return decoded(r.status, r.read())[2].decode("utf-8", "replace")
        except Exception as e:
            err = e
            time.sleep(3 * (i + 1))
    raise err


def list_copies():
    rows = json.loads(_get(f"https://web.archive.org/cdx/search/cdx?url={PREFIX}&matchType=prefix&output=json"
                           "&fl=original,timestamp,digest&filter=statuscode:200&limit=5000"))[1:]
    out = defaultdict(list)
    for url, ts, _ in rows:
        slug = re.split(r"[?#]", url)[0].rstrip("/").split("/")[-1]
        if slug != "misalignment-reports":
            out[slug].append([ts, url])
    LIST.write_text(json.dumps({k: sorted(v) for k, v in sorted(out.items())}, indent=0))
    print(len(out), "reports,", sum(map(len, out.values())), "copies")


def readable(t: str) -> bool:
    """False for an interstitial page or a copy archived in a compression we cannot open.
    An unreadable copy is skipped and counted, never compared: it would look like a total rewrite."""
    return len(t.split()) > 150 and t.count("\ufffd") < 5 and t.startswith("# ")


def fetch_copy(job):
    slug, ts, url = job
    f = DIR / slug / f"{ts}.txt"
    if f.exists():
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    try:
        t = main_content(html_to_text(_get(f"https://web.archive.org/web/{ts}if_/{url}")))
        if readable(t):
            f.write_text(t)
        else:
            print("unreadable copy skipped", slug[:40], ts)
    except Exception as e:
        print("failed", slug[:40], ts, repr(e)[:80])


FURNITURE = re.compile(r"^(#+|-|Share|Summary|Listen|Loading…|View source image.*|\(opens in a new window\))?$")


def lines(text: str, heads=frozenset()) -> list[str]:
    """Sentences, one per line, without page furniture or headings, so that a re-flowed paragraph is not an edit."""
    text = re.split(r"\nResearch\s*\n(?:- )?\s*Research Index", text)[0]  # site footer
    out = []
    for l in text.replace("(opens in a new window)", "").splitlines():
        l = re.sub(r"^(#+|-) ?", "", l.strip())
        if not FURNITURE.match(l) and l not in heads:
            out += [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z“\"])", l) if s]
    return out


def edits(old: str, new: str) -> list[dict]:
    heads = {h.strip() for h in re.findall(r"^#+[ \t]*\n?(.+)$", old + "\n" + new, re.M)}  # the side menu repeats these
    a, b = lines(old, heads), lines(new, heads)
    sm = difflib.SequenceMatcher(None, [norm(x).replace(" ", "") for x in a], [norm(x).replace(" ", "") for x in b], autojunk=False)
    return [{"before": a[i1:i2], "after": b[j1:j2]} for op, i1, i2, j1, j2 in sm.get_opcodes() if op != "equal"]


def updated_field(text: str):
    m = re.search(r"(?:Last updated|Report updated|Report date): ([^\n]+)", text)
    return m.group(1).strip() if m else None


def compare():
    rows = []
    for slug in json.loads(LIST.read_text()):
        copies = sorted((DIR / slug).glob("*.txt"))
        live = latest(doc_id(f"https://{PREFIX}{slug}/"))
        seq = [(c.stem, c.read_text()) for c in copies] + ([(live.name[:10].replace("-", "") + "-live", live.read_text())] if live else [])
        steps = []
        for (t0, x), (t1, y) in zip(seq, seq[1:]):
            e = edits(x, y)
            if e:
                steps.append({"from": t0, "to": t1, "updated_before": updated_field(x), "updated_after": updated_field(y), "edits": e})
        rows.append({"slug": slug, "copies_compared": len(seq), "first": seq[0][0] if seq else None, "steps": steps})
    (ROOT / "data" / "private" / "revisions_full.json").write_text(json.dumps(rows, indent=1))
    # Public record: which pages changed and when. Full before/after text stays local.
    (ROOT / "data" / "records" / "revisions.json").write_text(json.dumps(
        [{"slug": r["slug"], "first_copy": r["first"], "copies_compared": r["copies_compared"],
          "changes": [{"from": s["from"], "to": s["to"], "last_updated_before": s["updated_before"],
                       "last_updated_after": s["updated_after"], "edits": len(s["edits"]),
                       "only_training_notice_added": all(not e["before"] and "canary" in " ".join(e["after"]) for e in s["edits"])}
                      for s in r["steps"]]} for r in rows], indent=1))
    for r in rows:
        n = sum(len(s["edits"]) for s in r["steps"])
        print(f"{r['copies_compared']:3} copies {n:4} edits  {r['slug'][:70]}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "list":
        list_copies()
    elif cmd == "get":
        mode, part = (sys.argv[2:] + ["first", ""][len(sys.argv) - 2:])[:2]
        jobs = [(s, ts, u) for s, v in json.loads(LIST.read_text()).items() if part in s
                for ts, u in (v if mode == "all" else v[:1])]
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(fetch_copy, jobs))
        print("done", len(jobs))
    else:
        compare()
