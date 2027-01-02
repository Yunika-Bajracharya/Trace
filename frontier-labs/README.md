# trace-labs

What AI labs disclose about their own models, what they say they fixed, and whether anyone checked.

This is the self-disclosure half of TRACE. Yunika's dashboard tracks outside evaluators' findings and has a slot for
developers' own evaluations that is still empty (`own` is false on all 211 findings). This repo fills that slot, and covers
the frontier-lab scope in Kunal's Run1 note: OpenAI, Anthropic, Google DeepMind, Meta, SpaceXAI, 2026.

**Status: draft. No label here has been checked by a person yet.** `human_reviewed` is false on every record.

## One command per lab

```bash
set -a; . ./.env; set +a
python3 -m trace_labs.pipeline OpenAI --dry      # say what each step would do, call nothing
python3 -m trace_labs.pipeline OpenAI            # find new cards, read them, label them, write the records
python3 -m trace_labs.pipeline Anthropic         # the same for another lab
python3 -m trace_labs.pipeline OpenAI 2026-08-29 # only since the study's cutoff, instead of all of 2026
```

Free models only, so nothing can be charged. Every step resumes, so a second run does no new work, and a step that
fails is reported while the rest still run. It ends by writing `data/records/needs_a_person_<lab>.json`: the findings
the two judges disagree on, anything unlabelled, and any card that could not be read.

Another lab needs its own entry in `INDEX` in `trace_labs/cards.py`: the page where it lists its cards, and one
pattern with named groups for the title, date and link. OpenAI and Anthropic are there. A date may be
`2026-09-03` or `September 2026`, and a link may be a slug or a full address, so most labs need nothing else.
Everything after that step is already shared.

`python3 -m trace_labs.cards find OpenAI` on its own compares the lab's own index with `config/cards.json` and adds what
is missing. New cards arrive unread, with `scope` guessed: `frontier` for text and agent models, `product` for image,
sound, voice and classifier cards, which are listed for coverage but left out of the dataset. Check that guess.

## Looking for a response in later documents

A lab can answer a finding in a document it publishes later, not only in the card that reported it. For each
finding by an outside tester, this searches everything that lab published **after** that card, ranks the
passages, and has two judges read the best ones:

```bash
python3 -m trace_labs.trace later OpenAI      # one lab at a time, or let the pipeline do it
python3 -m trace_labs.trace later-build       # -> data/records/later_responses.json
```

The pipeline runs both as its last step, so a response the lab published later becomes the finding's
action level in `card_findings.jsonl` and on the dashboard, dated by the document it was found in.

The date limit matters: without it a finding matches its own card and looks as though the lab answered itself.
Only the labs' own cards are searched, so "None" means none found there, never none anywhere. A finding is
searched again whenever the lab publishes another card, because its search id carries the newest document read.

## Deciding what a model cannot

The pipeline never guesses. Where the two judges disagree, the label is `split` and the finding is listed in
`data/records/needs_a_person_<lab>.json`. `trace_labs/review.py` builds a page for working through that list
(`review make`, then `review apply FILE`), but it is not part of the pipeline and no label has been through it.

## Running it every day

`automation/trace-daily.yml` is a GitHub Actions workflow: one run a day, one job per lab, free models only, and
it commits whatever changed back to this branch. It is not switched on. The file says what has to happen first:
the OpenRouter key added as a repository secret, and the file copied to `.github/workflows/` on the default
branch, because GitHub only runs scheduled workflows from there.

`python3 -m trace_labs.models build` writes `config/models.json`: every model these five labs released in 2026, with
country, release date and whether training compute is above the 10^25 FLOPs line in Kunal's Run1 note. Compute comes
from Epoch AI's public table with its own confidence rating, and is `"unknown"` when no public figure exists, which is
the usual case. We never estimate it.

## What is in it (2 Jan 2027)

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
| Trackability (A/B/C) from free models | Three free judges against the study's human labels on 120 findings | **Fails.** Intellect-4 kappa 0.43, GLM-5.3 0.45, Particle-1 0.53, all below our 0.60 mark. A/B/C stays provisional and out of any headline |
| Fit to publish | Findings whose severity and response level are both settled | 167 of 925. The other 758 are in the review queue |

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
- The records here still show only responses found in the card that reported the finding. The search of later cards is built but has not finished a full run.
- The dashboard does not read `card_findings_export.json` yet.
- Severity of the 29 reports comes from three companies' models. The other fields on the 29 reports (fix, tested, how found) still come from two Claude models.
- The earliest archived copies date from 21 Nov 2026, so earlier edits cannot be seen.
- Page text belongs to the labs and stays in `data/private`, which git ignores. Only short quotes are published.
