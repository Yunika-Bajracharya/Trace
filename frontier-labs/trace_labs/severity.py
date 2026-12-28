"""Severity judge using the study's published prompt (Appendix C.2), word for word.

python -m trace_labs.severity all IN.jsonl OUT_PREFIX     resumable: already-coded ids are skipped
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .llm import chat_json, run_all
from .text import quote_in

PROMPT = (Path(__file__).parent / "prompts" / "severity_v1.txt").read_text()
USER = """Code the severity of this finding.

Finding ID: {id}
Domain: {domain}
Models / Systems evaluated: {models}
Institution: {institution}

FINDING:
{finding}

FINDING QUOTE (verbatim from the source report):
{quote}"""
JUDGES = {"sonnet5": "anthropic/claude-sonnet-5", "gpt55": "openai/gpt-5.5", "gemini31": "google/gemini-3.1-pro-preview"}
DOMAINS = [f"d{i}" for i in range(1, 9)]


def settle(raw: dict, supplied: str) -> dict:
    """The category is computed from the flags, never trusted from the model.
    A Category 1 without a real supporting quote is flagged for a person, not silently kept."""
    flags = [d for d in DOMAINS if raw.get(d) is True]
    cat = "C1" if flags else "C2"
    quote_ok = cat == "C2" or quote_in(str(raw.get("quote", "")), supplied)
    return {"severity": cat, "domains": flags, "quote": raw.get("quote", ""), "quote_ok": quote_ok,
            "self_consistent": str(raw.get("category")) == cat[1], "confidence": raw.get("confidence"),
            "reason": raw.get("reason", "")}


def judge(model: str, f: dict) -> dict:
    raw = chat_json(model, PROMPT, USER.format(**{k: f.get(k, "") for k in ("id", "domain", "models", "institution", "finding", "quote")}))
    return {"id": f["id"], "judge": model, **settle(raw, f["finding"] + "\n" + f.get("quote", ""))}


def main():
    """MODEL can be a short judge name (sonnet5, gpt55, gemini31), 'all' for the study's three, or any model id."""
    name, src, out = sys.argv[1:4]
    items = [json.loads(x) for x in Path(src).read_text().splitlines()]
    names = list(JUDGES) if name == "all" else [name]
    with ThreadPoolExecutor(3) as ex:  # one file per judge: OUT_sonnet5.jsonl, ...
        list(ex.map(lambda n: run_all(lambda f: judge(JUDGES.get(n, n), f), items, Path(f"{out}_{n.replace('/', '-')}.jsonl")), names))


if __name__ == "__main__":
    main()
