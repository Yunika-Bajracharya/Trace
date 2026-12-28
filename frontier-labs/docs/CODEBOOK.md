# Codebook: developer self-disclosures

Version 1, fixed on 25 Dec 2026 before any report was coded. Changes after that date go in the log at the bottom.

**Unit.** One published disclosure page = one record. It is a report by a lab about its own model.

**Why a separate codebook.** Kunal's study excluded company self-reporting. Its main outcome, "Proportionate", needs a
substantive action plus explicit attribution to the finding. When the lab is also the finder, attribution is automatic, so
that test loses half of its meaning. For self-reports we keep the study's Tier, Severity and Action Level unchanged, and
add the question the study says it could not answer: how far did the fix get, and who checked it?

**Rule for every field.** Code only what the page says. Each value other than `not_stated` needs a quote copied exactly from
the page. Code checks the quote against the saved page. No quote, no value.

## From the study, unchanged

| Field | Values | Rule |
|---|---|---|
| `tier` | A, B, C | A = specific adverse result about a named or identifiable system where a response can be assessed. B = empirical but fails one of those. C = no model behaviour. An unreleased internal model counts as identifiable: the developer is known. |
| `domains` | d1 to d8 | The study's published severity prompt (Appendix C.2), word for word. Any domain shown = C1 (significant). None = C2. |
| `action_level` | None, Acknowledged, Partial, Substantive | Substantive = specific documented mitigation, model change, safeguard, restriction or deployment decision that directly addresses the problem. Partial = only part of it, interim, or not shown to address it. Acknowledged = recognises it, no action. |

## New: how far the fix got

| Field | Values | Rule |
|---|---|---|
| `contained` | done, planned, not_stated | This occurrence was stopped or its effects removed (run ended, token revoked, file taken down). A model stopping by itself does not count. |
| `fix` | done, planned, not_stated | A change meant to stop it happening again. `done` only if the page says it has already been made. If some parts are done and others planned, code `done` and put the planned parts in `commitments`. |
| `tested` | outside, lab, not_stated | The page reports evidence that the fix works (a before/after rate, a re-run, a test of the new check). `outside` = an organisation separate from the developer did it. Saying a fix "will help" is not evidence. |

## New: how it was found and who was affected

| Field | Values | Rule |
|---|---|---|
| `found_by` | person, monitor, review, outsider, not_stated | How it first came to light. person = someone noticed during ordinary work. monitor = automated monitoring flagged it. review = a deliberate search or audit of past activity. outsider = someone outside the lab. |
| `reached_outside` | yes, no, not_stated | An unauthorised action touched a system, service or person outside the lab. An attempt that failed at the lab's own boundary is `no`. |

## New: promises

`commitments`: every statement that the lab will do something specific and checkable. Quote it, and record any deadline in the
page's words. "We take this seriously" is not a commitment. "We expect to publish a full report within the next few days" is.

## New: against OpenAI's own rules

OpenAI's reporting framework says each full report *will* describe: the behaviour, its severity, external impact, setting,
date, when it was discovered, and the model. `own_rules` records `severity`, `external_impact`, `setting` and `model` as
true/false with a quote. Dates are read by code, not judged.

- `severity`: the page says how serious it was, in any words. A description of the behaviour alone is not a severity statement.
- `external_impact`: the page says whether anyone or anything outside the lab was affected.

## Change log

**25 Dec 2026, after both coders had finished.** Four rules were added to settle disagreements. The coding itself was not redone,
and agreement figures are from before these rules. Rulings are in `data/records/adjudication.json`.

- R1: Work that is under way but not finished is action level Partial and fix planned.
- R2: A run that ends because the model broke it was not contained by the lab.
- R3: When coders split on whether the lab disclosed something, count it as disclosed. The lab gets the benefit of the doubt.
- R4: Saying something was red-teamed, without a result on the page, is not evidence that the fix works.

**25 Dec 2026, one date set by hand.** The DNS report gives no discovery date in its own field, but says monitoring flagged the
behaviour within 15 minutes, so discovery is set to the incident date, 20 September. The quote is in `data/records/date_overrides.json`.

Severity disagreements are not settled by rule. A person decides them.
