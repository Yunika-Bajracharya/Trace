# What counts as working

Fixed on 25 Dec 2026, before results. Proposed by Haleema for team agreement.

| Part | Measure | Pass mark | Why this mark |
|---|---|---|---|
| Collector | Sources read or recorded as blocked | 100%, no silent gaps | The study's rule: a blocked source is not a negative result |
| Quotes | Published quotes found word for word in the saved page | 100% | Checked by code, so there is no reason to accept less |
| Severity judge | Agreement with final human labels, Cohen's kappa | 0.80 or more | Common "strong agreement" line; the study's three judges reached 0.88 to 0.91 |
| Severity judge | Share of human C1 findings it misses | 10% or less | A missed serious finding is the costly error; a false alarm only costs review time |
| Coding of self-reports | Agreement between two independent coders, per field | kappa 0.60 or more to use a field in a headline | Below that the rule is too vague and must be rewritten, not averaged away |
| Human check | Blind relabel by people who have not seen model votes | Report it, no pass mark | The study's human labels were made with the votes visible |

Added 31 Dec 2026, before the runs below were scored, when the per-lab pipeline was built:

| Part | Measure | Pass mark | Why this mark |
|---|---|---|---|
| Trackability (A/B/C) | Agreement with the study's human trackability on its own 120 findings, kappa | 0.60 or more to use in a headline | Same bar as our other coded fields |
| Trackability (A/B/C) | Share of human A findings called B or C | 10% or less | Calling a trackable finding untrackable drops it from the analysis, the costly error here |
| Finding new cards | A card removed from the config is found again, with the same date and link | Yes, every time | Silent coverage gaps are the failure the collector exists to prevent |
| Running twice | A second run does no new model work | Yes | Resumable steps, so a daily run is cheap and safe to repeat |
| Access (pre/post-deployment) | Cannot be scored against the study: no finding is in both sets | Report as untested | Honest gap, not a pass |

A field that misses its mark is reported as missing it and is not used in headline numbers.

## Results, 25 Dec 2026

The marks above were committed to git before the report coding and the Haiku test were scored. The local Qwen run had already judged 13 of its 120
findings at that commit, and the script that scores judges had not been written. The marks have not been changed.

| Part | Result | Met? |
|---|---|---|
| Collector | 12 of 12 sources and 29 of 29 reports read. One page had been saved garbled and counted as read; found, fixed, re-read | Yes, after a fix |
| Quotes | 471 of 471 found on the page | Yes |
| Severity judge, local Qwen 3.5 9B | kappa 0.63 (0.49 to 0.76), missed 24 of 60 serious findings | **No** |
| Severity judge, Claude Haiku | kappa 0.75 (0.63 to 0.86), missed 15 of 60 | **No** |
| Coding, per field | kappa 0.78 to 1.00 on the ten fields where it can be calculated. Two fields had one value throughout, so kappa is undefined | Yes |
| Human check | Page ready, no one has labelled yet | Not started |

Notes on the judge test:

- The 120 findings are half serious and half not, so kappa is re-weighted to the study's real mix of 316 to 804.
- Haiku judged in batches of 30. The study's judges saw one finding at a time. That difference may cost Haiku some accuracy.
- The study's human labels were made with the study judges' votes visible, so those three judges have an advantage here.
- The dataset is public. A model could have seen it in training.

## Results, 28 Dec 2026: the study's three judges, run by us

Same 120 findings, same prompt, one finding at a time, through OpenRouter.

| Judge | Agrees with human label | Missed serious | Kappa | Met? |
|---|---|---|---|---|
| Claude Sonnet 5 | 114 of 120 | 3 of 60 | 0.88 | Yes |
| GPT-5.5 | 106 of 120 | 12 of 60 | 0.79 | **No** |
| Gemini 3.1 Pro | 116 of 120 | 2 of 60 | 0.92 | Yes |
| **Majority of three** | **115 of 120** | **4 of 60** | **0.92** | **Yes** |

- 4 of 60 is 6.7%, inside the 10% mark, but the sample is small: the plausible range is 3% to 16%.
- Own-maker test: Claude +0.2 points (-3.4 to +4.1), GPT -0.3 (-4.5 to +3.8), Gemini +4.7 (-2.0 to +12.8), where plus means harsher on
  its own maker. No sign of favouritism, but effects of a few points cannot be ruled out, and it covers severity only.

## Results, 28 Dec 2026: free models

Same 120 findings and prompt, but ten findings per call. Used only for provisional labels.

| Judge | Agrees with human label | Missed serious | Kappa | Met? |
|---|---|---|---|---|
| Intellect-4 | 113 of 120 | 7 of 60 | 0.92 | **No**, misses too many |
| Particle-1 | 109 of 120 | 10 of 60 | 0.85 | **No**, misses too many |
| Significant if either says so | 113 of 120 | 6 of 60 | not calculated | Only just: 6 of 60 is exactly 10% |

- The either-one rule was chosen after seeing these results, so treat the last row as a guide, not a proper test.
- Every finding the two split on goes to a person. Final labels should come from the study's three judges or people.

### Lab responses from the free models: not good enough to use

- On 110 outside testers' findings the two models gave the same response level only 45 times (kappa 0.17). On the simpler question "did the lab
  say it did something about this?" kappa is 0.51, below our 0.60 mark. Tier is fine (kappa 0.69).
- So every claimed action was read again against the card. For OpenAI, Google and Meta, 1 of 22 held up as a fix and 4 as plans. The 14 for
  Anthropic still need a person. See `data/records/action_check.json`.

## Results, 31 Dec 2026: the OpenAI pipeline

Against the marks set earlier the same day, before any of this was scored.

| Part | Result | Met? |
|---|---|---|
| Finding new cards | OpenAI lists 41 cards; 6 were missing from the config and were added. Removing `gpt-6-2-cyber` from a copy of the config had it found again with the same date, link and scope; nothing else changed | Yes |
| Running twice | Second run: 0 cards to add, 0 cards to download, 0 findings to read, 0 severity calls | Yes |
| Trackability (A/B/C), kappa | Intellect-4 0.43 on the 105 of 120 it coded; Particle-1 0.53 and GLM-5.3 0.45, both on 120 of 120 | **No**, all three below 0.60 |
| Trackability, human A called B or C | Intellect-4 5 of 35 (14%); Particle-1 0 of 37 (0%) | **No** for Intellect-4, yes for Particle-1 |
| Access (pre/post-deployment) | No finding is in both our set and the study's, so there is nothing to score it against | Untested |

So A/B/C from the free models is **not good enough for a headline number**. It stays in the records as a provisional label with the judge
named, and the 64 findings the two judges split on go to a person. This matches the 28 Dec result on response levels: these models can read a
card, but they are weak on our coding rules.

The test gives each judge the finding and quote with no card passage, so it tests the tier rules alone. In the pipeline the same judge also
sees the card around the quote, which may help or may not; that has not been measured.

### What the OpenAI run produced

- 41 cards listed, 6 added (all image, sound or classifier cards, marked out of scope). 58 cards in scope, unchanged.
- OpenAI's own 223 findings now carry severity, A/B/C, response level and whether a fix was tested. Before this run they had severity only.
- Severity C1 127, C2 96. A/B/C: A 139, B 19, C 1, split 64. Response: Acknowledged 48, Substantive 31, None 31, Partial 12, split 101.
- Needs a person for OpenAI: 40 findings where the two judges split on severity, and 160 where they split on A/B/C or on the response
  level (136 of OpenAI's own 223, 24 of the 38 outside ones). Nothing is left with no label at all.
- The other four labs' own findings (592) are untouched. The pipeline runs one lab at a time, by design.

### A third model, and a majority of three, 2 Jan 2027

Same 120 findings, same prompt, same 0.60 mark.

| Judge | Coded | Agrees | Kappa | Human A called B or C |
|---|---|---|---|---|
| Intellect-4 | 105 of 120 | 66 | 0.43 | 5 of 35 |
| Particle-1 | 120 of 120 | 83 | 0.53 | 0 of 37 |
| GLM-5.3 | 120 of 120 | 76 | 0.45 | 0 of 37 |
| Majority of the three | 104 of 105 all three coded | 68 | 0.47 | 0 of 35 |
| Only where all three agree | 72 | 53 | 0.57 | 0 of 30 |

None of these meets 0.60, so a third model does not fix it. A majority is no better than the best single model, and taking only the findings
where all three agree still falls short while throwing away a third of them.

**But every error runs one way.** Across 104 findings with a majority, no finding a person called A was called B or C. The mistakes are all
the other direction: 18 of the 40 human B findings were called A, and 18 of the 29 human C findings were called A or B. The models are too
generous, never too strict.

That makes A/B/C from free models unusable as a final label but sound as a **filter**. On this test a person who checked only the findings the
models called A would have seen all 35 genuinely trackable ones while reading 60 of 104 — about 40% less reading, with nothing trackable lost.
That is how the codes in `card_findings.jsonl` should be used until a person has been through them.

The test takes model names now: `python3 -m trace_labs.backtest tier glm` or `... tier intellect,particle,glm`.

## Results, 2 Jan 2027: the pipeline as a tool

Two faults were found by running the pipeline against a copy of the repo that had been made to forget one real card,
and both are fixed:

| Fault | What happened | Now |
|---|---|---|
| A new card was found but not used | Step 1 added the card and step 2 downloaded it, but steps 3 to 7 had already decided what to work on, so the new card's findings were not read or labelled until someone ran the command a second time. The run still said it had succeeded | Each step looks up its own input when it starts. One run now finds, reads and labels a new card. Tested by deleting `gpt-6-luna-october-28-2026-addendum` from a copy: one run recovered all 8 of its findings |
| A run without the key looked fine | With no key loaded, every call went to a local model that is not there, so steps hung or failed one by one and the command still exited green | The run stops at once and prints the line to type. Failed steps are counted, and the command exits red so a scheduled run that half-worked cannot look fine |

Also fixed: findings the judges split on were exported to the dashboard with an empty response status, and a model
name that came back as a list was exported as a list where the site expects text. Both would have broken the site.
Only findings whose labels are settled are exported now: 167 of 925.

Tests: 33 pass, including three that fail if either fault comes back.
