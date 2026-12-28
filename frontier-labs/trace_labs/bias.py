"""Does a judge go easier on its own maker's models? Uses the study's three votes on its 1,120 findings.

python -m trace_labs.bias

For each judge: how often it says "significant" compared with the average of the other two judges on the SAME findings, for
findings about its own maker and for findings about other developers. The difference between those two gaps is the own-maker effect.
"""
import csv
import json
import random
import re

from .fetch import ROOT

MAKERS = {"OpenAI": r"OpenAI|GPT|\bo[134]\b|ChatGPT|Codex|Sora", "Anthropic": r"Anthropic|Claude|Opus|Sonnet|Haiku|Mythos|Fable",
          "Google": r"Google|DeepMind|Gemini|Gemma|PaLM|Bard", "Other": r"Llama|Meta\b|Muse|DeepSeek|Qwen|Mistral|Mixtral|Grok|GLM|Kimi|Phi|Nemotron|Command R|Cohere"}
JUDGE = {"Sonnet5 vote": "Anthropic", "GPT-5.5 vote": "OpenAI", "Gemini3.1 vote": "Google"}


def makers(r):
    return {m for m, p in MAKERS.items() if re.search(p, r["Models / Systems"])}


def gap(rows, judge):
    others = [j for j in JUDGE if j != judge]
    return sum((r[judge] == "C1") - sum(r[o] == "C1" for o in others) / 2 for r in rows) / len(rows)


def redraw(rows, rng):
    """Draw whole reports, not single findings: findings from one report are not independent."""
    by = {}
    for r in rows:
        by.setdefault(r["Report ID"], []).append(r)
    ids = list(by)
    return [r for i in rng.choices(ids, k=len(ids)) for r in by[i]]


def main():
    rows = [r for r in csv.DictReader(open(ROOT / "data/gold/dataset.csv")) if all(r[j] in ("C1", "C2") for j in JUDGE)]
    single = [(r, next(iter(m))) for r in rows if len(m := makers(r)) == 1]  # one developer only, so "own" is clear
    rng, out = random.Random(0), []
    for j, maker in JUDGE.items():
        own, rest = [r for r, m in single if m == maker], [r for r, m in single if m != maker]
        diffs = sorted(gap(redraw(own, rng), j) - gap(redraw(rest, rng), j) for _ in range(2000))
        out.append({"judge": j, "maker": maker, "own_n": len(own), "other_n": len(rest), "gap_own": gap(own, j), "gap_other": gap(rest, j),
                    "effect": gap(own, j) - gap(rest, j), "range95": [diffs[50], diffs[1949]]})
        o = out[-1]
        print(f"{j:15} own {o['own_n']:3} findings: {o['gap_own']:+.1%} vs other judges | others' {o['other_n']:3}: {o['gap_other']:+.1%} "
              f"| own-maker effect {o['effect']:+.1%} ({diffs[50]:+.1%} to {diffs[1949]:+.1%})")
    (ROOT / "data/records/judge_bias.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
