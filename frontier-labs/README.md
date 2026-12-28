# trace-labs

What AI labs disclose about their own models, what they say they fixed, and whether anyone checked.

This is the self-disclosure half of TRACE. Yunika's dashboard tracks outside evaluators' findings and has a slot for
developers' own evaluations that is still empty (`own` is false on all 211 findings). This repo fills that slot, and covers
the frontier-lab scope in Kunal's Run1 note: OpenAI, Anthropic, Google DeepMind, Meta, SpaceXAI, 2026.

**Status: draft. No label here has been checked by a person yet.** `human_reviewed` is false on every record.

## What is in it (28 Dec 2026)

| Part | What it does | Result so far |
|---|---|---|
| Judge test | The study's three judges, run by us through OpenRouter, on 120 findings people already labelled | Majority agrees on 115 of 120, kappa 0.92, misses 4 of 60 serious ones. Passes both marks |
| Own-maker test | Does a judge go easier on its own company's models? Uses the study's votes | No sign of it in 647 findings about a single developer |
| OpenAI's 29 reports | Severity from the three judges, on OpenAI's own words | 21 significant, 8 not; judges unanimous on 22 |
| Cards since 29 Aug | Two models read each card, code checks every quote. Gemini and GPT read most; free models read Meta's | 925 findings from 28 cards and all five labs, 110 of them by outside testers |
| Severity of those findings | Two free models (Intellect-4, Particle-1), significant if either says so | **Provisional.** Outside testers: 79 of 110 significant. Labs' own tests: 449 of 815. The two models disagree on 143, which need a person or the three main judges |
| Did the lab act on it? | Two free models, then a second read of every claimed action | For the 62 outside findings about OpenAI, Google, Meta and SpaceXAI: 1 fix, 4 plans. 14 claims by Anthropic not checked yet. See `data/records/action_check.json` |
| New responses | Did the labs' later cards answer the study's 99 unanswered findings about them? | 1 clear, 1 likely, 9 weak matches on topic only. Only system cards and safety reports were searched |
| Collector, revision check, promise tracing | Reads the labs' pages, compares archived copies, looks for later proof of a promised fix | See `data/records/revisions.json` and `promises.json` |

## Run it

Python 3.12, no packages needed except `pypdf` for PDF system cards.

```bash
python3 -m unittest discover tests
python3 -m trace_labs.fetch
python3 -m trace_labs.records dates
python3 -m trace_labs.records build
python3 -m trace_labs.agree
python3 -m trace_labs.backtest
python3 -m trace_labs.bias
```

With an OpenRouter key in `.env` (costs money, resumable, spend is logged in `data/private/llm_costs.jsonl`):

```bash
set -a; . ./.env; set +a
python3 -m trace_labs.findings extract 2026-08-29
python3 -m trace_labs.findings list 2026-08-29
python3 -m trace_labs.findings severity 2026-08-29
python3 -m trace_labs.findings response 2026-08-29
python3 -m trace_labs.findings build
python3 -m trace_labs.trace run && python3 -m trace_labs.trace build
```

Free models only (nothing can be charged, slower):

```bash
python3 -m trace_labs.batch label intellect,particle 2026-08-29 outside
python3 -m trace_labs.batch respond intellect,particle 2026-08-29 outside
python3 -m trace_labs.findings build-free
```

To label by hand without seeing any model vote, open `docs/label_new.html` in a browser.

`records build` stops with an error if any quote, promise or date is not on the saved page.

## Read next

- [docs/CODEBOOK.md](docs/CODEBOOK.md): the coding rules, fixed before coding
- [docs/SUCCESS_MEASURES.md](docs/SUCCESS_MEASURES.md): pass marks, fixed before results, with the results
- [docs/DECISIONS.md](docs/DECISIONS.md): architecture choices and the evidence for each
- [docs/OPENROUTER.md](docs/OPENROUTER.md): can we use OpenRouter with Claude Code?

## Limits

- Only OpenAI publishes a report series like this. Being in this data is a sign of openness, not of being worse.
- "Not stated" means not stated on the report page. The lab may have done it, or said it elsewhere.
- The 925 findings were pulled out because they looked safety-relevant, so their share of significant ones cannot be compared with the study's.
- A lab response was looked for only in the card that reported the finding.
- Severity of the 29 reports comes from three companies' models. The other fields on the 29 reports (fix, tested, how found) still come from two Claude models.
- The earliest archived copies date from 21 Nov 2026, so earlier edits cannot be seen.
- Page text belongs to the labs and stays in `data/private`, which git ignores. Only short quotes are published.
