"""HTML/PDF to plain text, and the quote check every record must pass."""
import re
import unicodedata
from html.parser import HTMLParser

BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "h5", "tr", "section", "br", "ul", "ol",
         "table", "blockquote", "header", "footer", "nav", "main", "article"}
SKIP = {"script", "style", "noscript", "svg"}


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.out, self.skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.skip += 1
        if tag in BLOCK:
            self.out.append("\n")
        if tag in ("h1", "h2", "h3", "h4"):
            self.out.append("#" * int(tag[1]) + " ")
        if tag == "li":
            self.out.append("- ")

    def handle_endtag(self, tag):
        if tag in SKIP and self.skip:
            self.skip -= 1
        if tag in BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def html_to_text(raw: str) -> str:
    p = _Text()
    p.feed(raw)
    t = "".join(p.out).replace("\xa0", " ").replace("\u2060", "")
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\n\s*\n+", "\n", t).strip()


def main_content(text: str) -> str:
    """Drop site navigation: keep from the first H1 to the 'Keep reading' / footer block.
    A menu change must not look like a revised report."""
    start = re.search(r"^# ", text, re.M)
    t = text[start.start():] if start else text
    end = re.search(r"^## (Keep reading|ResearchResearch)|^OpenAI © ", t, re.M)
    return (t[:end.start()] if end else t).strip()


def pdf_to_text(path) -> str:
    from pypdf import PdfReader
    return "\n".join(f"[page {i}]\n{pg.extract_text() or ''}"
                     for i, pg in enumerate(PdfReader(str(path)).pages, 1))


def norm(s: str) -> str:
    """Fold typography only (quotes, dashes, spaces, case). Never folds words."""
    s = unicodedata.normalize("NFKC", s)
    s = s.translate(str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-",
                                   "‑": "-", "\u00ad": None, "\u200b": None, "\u2060": None}))
    s = re.sub(r"-\s*\n\s*", "-", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def quote_in(quote: str, source: str, min_chars: int = 15) -> bool:
    """True only if the quote is really in the source. '[...]' or '…' may join verbatim parts,
    which must then appear in the same order."""
    parts = [norm(p) for p in re.split(r"\[?(?:\.\.\.|…)\]?", quote) if norm(p)]
    if not parts or sum(map(len, parts)) < min_chars:
        return False
    src, pos = norm(source), 0
    for part in parts:
        i = src.find(part, pos)
        if i < 0:
            return False
        pos = i + len(part)
    return True
