"""Snapshot store. Every fetch is logged; a blocked page is recorded as blocked, never as empty.

python -m trace_labs.fetch            fetch every source in config/sources.json, plus OpenAI incident reports
"""
import datetime as dt
import difflib
import gzip
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from .text import html_to_text, main_content

ROOT = Path(__file__).resolve().parent.parent
STORE = ROOT / "data" / "private" / "snapshots"
MANIFEST = ROOT / "data" / "manifest.jsonl"
UA = "Mozilla/5.0 (compatible; research-collector/0.1)"


def doc_id(url: str) -> str:
    u = urlsplit(url)
    return re.sub(r"[^a-z0-9]+", "-", (u.netloc.replace("www.", "") + u.path).lower()).strip("-")


@lru_cache(maxsize=None)
def _robots(origin: str):
    rp = urllib.robotparser.RobotFileParser()
    try:
        with urllib.request.urlopen(urllib.request.Request(origin + "/robots.txt", headers={"User-Agent": UA}), timeout=15) as r:
            rp.parse(r.read().decode("utf-8", "replace").splitlines())
    except Exception:
        rp.parse([])  # no readable robots.txt: the convention is that everything is allowed
    return rp


def decoded(status, body: bytes):
    """Some servers compress even when not asked. Open gzip; anything else unreadable is an error, never 'ok'."""
    try:
        body = gzip.decompress(body) if body[:2] == b"\x1f\x8b" else body
    except (OSError, EOFError):
        return "error", status, b""
    if body[:4] != b"%PDF" and body[:4000].decode("utf-8", "replace").count("\ufffd") > 5:
        return "error", status, b""
    return "ok", status, body


def get(url: str, timeout: int = 30):
    """-> (outcome, http_status, body). outcome: ok | blocked | missing | error | disallowed"""
    u = urlsplit(url)
    if not _robots(f"{u.scheme}://{u.netloc}").can_fetch(UA, url):
        return "disallowed", None, b""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=timeout) as r:
            return decoded(r.status, r.read())
    except urllib.error.HTTPError as e:
        kind = {401: "blocked", 403: "blocked", 429: "blocked", 404: "missing", 410: "missing"}.get(e.code, "error")
        return kind, e.code, b""
    except Exception:
        return "error", None, b""


def latest(did: str):
    files = sorted((STORE / did).glob("*.txt"))
    return files[-1] if files else None


def snapshot(url: str, lab: str, cls: str, now: str | None = None, fetched=None) -> dict:
    now = now or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    outcome, status, body = fetched or get(url)
    row = {"doc": doc_id(url), "lab": lab, "class": cls, "url": url, "fetched": now,
           "outcome": outcome, "http": status}
    if outcome == "ok":
        raw = body.decode("utf-8", "replace")
        text = main_content(html_to_text(raw)) if "<html" in raw[:3000].lower() else raw
        row["sha"] = hashlib.sha256(text.encode()).hexdigest()[:16]
        row["words"] = len(text.split())
        prev = latest(row["doc"])
        old = prev.read_text() if prev else None
        row["change"] = "new" if old is None else "same" if old == text else "revised"
        if row["change"] != "same":
            d = STORE / row["doc"]
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{now}-{row['sha']}.txt").write_text(text)
        if row["change"] == "revised":
            row["diff"] = diff_stats(old, text)
        row["_raw"] = raw
    return row


def diff_stats(old: str, new: str) -> dict:
    a, b = old.splitlines(), new.splitlines()
    d = [x for x in difflib.unified_diff(a, b, lineterm="", n=0) if not x.startswith(("---", "+++", "@@"))]
    return {"lines_added": sum(x[0] == "+" for x in d), "lines_removed": sum(x[0] == "-" for x in d)}


def crawl(sources: list[dict], follow_classes=("incident reports",)) -> list[dict]:
    def one(s):
        rows = []
        row = snapshot(s["url"], s["lab"], s["class"])
        links = []
        if s["kind"] == "index" and row["outcome"] == "ok":
            links = sorted({urljoin(s["url"], m).rstrip("/") for m in re.findall(s["link_pattern"], row["_raw"])})
            links = [x for x in links if x != s["url"].rstrip("/")]
            row["links"] = links
        rows.append(row)
        if s["class"] in follow_classes:
            with ThreadPoolExecutor(6) as ex:
                rows += ex.map(lambda x: snapshot(x + "/", s["lab"], "incident report"), links)
        return rows

    with ThreadPoolExecutor(8) as ex:
        rows = [r for group in ex.map(one, sources) for r in group]
    for r in rows:
        r.pop("_raw", None)
    return rows


def main():
    rows = crawl(json.loads((ROOT / "config" / "sources.json").read_text())["sources"])
    MANIFEST.parent.mkdir(exist_ok=True)
    with MANIFEST.open("a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    for r in rows:
        print(f"{r['outcome']:8} {str(r['http']):5} {r.get('change', '-'):8} {len(r.get('links', [])):4} links  {r['lab']:16} {r['url']}")
    # A source that cannot be read is a coverage hole, so the daily job must go red, not quiet.
    sys.exit(1 if any(r["outcome"] in ("error", "missing") for r in rows) else 0)


if __name__ == "__main__":
    main()
