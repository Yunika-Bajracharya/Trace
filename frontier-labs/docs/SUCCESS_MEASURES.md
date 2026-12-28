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
