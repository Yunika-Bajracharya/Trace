"""One client for any OpenAI-compatible endpoint.

OpenRouter:  TRACE_LLM_URL=https://openrouter.ai/api/v1  TRACE_LLM_KEY=...   model "vendor/name"
Ollama:      (default) http://localhost:11434/v1          no key             model "qwen3.5:9b"
"""
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

COSTS = Path(__file__).resolve().parent.parent / "data" / "private" / "llm_costs.jsonl"
_lock = threading.Lock()


def read_by(r, seconds: float) -> bytes:
    """Whole reply or TimeoutError. The gateway sends blank keep-alive bytes, so a socket timeout alone never fires."""
    end, buf = time.time() + seconds, b""
    while chunk := r.read1(65536):
        buf += chunk
        if time.time() > end:
            raise TimeoutError(f"no full reply in {seconds}s")
    return buf


def chat_json(model: str, system: str, user: str, max_tokens: int = 8000, timeout: int = 300, effort: str = "low") -> dict:
    url = os.environ.get("TRACE_LLM_URL", "http://localhost:11434/v1")
    local = "localhost" in url
    body = {"model": model, "temperature": 0, "max_tokens": max_tokens,
            "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    # local models are too slow with hidden reasoning on
    body |= {"reasoning_effort": "none"} if local else {"reasoning": {"effort": effort}, "usage": {"include": True}}
    req = urllib.request.Request(url + "/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json",
                                  "Authorization": "Bearer " + os.environ.get("TRACE_LLM_KEY", "none")})
    free = model.endswith(":free")  # free providers throttle hard: keep trying at the pace they ask for
    tries = 60 if free else 4
    for attempt in range(tries):
        wait = 3 * 2 ** min(attempt, 3)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                reply = json.loads(read_by(r, timeout))
            break
        except urllib.error.HTTPError as e:
            if e.code not in (408, 429, 500, 502, 503, 524) or attempt == tries - 1:
                raise ValueError(f"HTTP {e.code}: {e.read()[:300]!r}") from None
            wait = max(3, int(e.headers["Retry-After"])) if (e.headers.get("Retry-After") or "").isdigit() else wait
        except (TimeoutError, ConnectionError, urllib.error.URLError):
            if attempt == tries - 1:
                raise
        time.sleep(wait)
    if "choices" not in reply:
        raise ValueError("no answer: " + json.dumps(reply)[:300])
    if not local:
        with _lock, COSTS.open("a") as f:
            f.write(json.dumps({"model": model, "cost": (reply.get("usage") or {}).get("cost")}) + "\n")
    text = reply["choices"][0]["message"].get("content") or ""
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError(f"no JSON in reply ({reply['choices'][0].get('finish_reason')}): " + text[:200])
    return json.loads(m.group(0))


def run_all(fn, items, out: Path, workers: int = 16):
    """fn(item) -> row with an 'id'. Resumable: finished ids are skipped, errors are retried next time and never hidden."""
    rows = [json.loads(x) for x in out.read_text().splitlines()] if out.exists() else []
    rows = [r for r in rows if "error" not in r]
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    done = {r["id"] for r in rows}
    todo = [i for i in items if i["id"] not in done]
    errors = 0

    def one(item):
        nonlocal errors
        try:
            r = fn(item)
        except Exception as e:
            r = {"id": item["id"], "error": repr(e)[:400]}
        with _lock, out.open("a") as w:
            errors += "error" in r
            w.write(json.dumps(r, ensure_ascii=False) + "\n")

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))
    print(f"{out.name}: {len(todo)} run, {errors} errors, {len(done)} already done", flush=True)
    return errors
