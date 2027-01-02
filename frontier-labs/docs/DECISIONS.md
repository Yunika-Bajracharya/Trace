# Architecture decisions

Proposed 25 Dec 2026, for the team to accept or change.

| # | Decision | Why | Evidence |
|---|---|---|---|
| 1 | A separate module that feeds Yunika's site, not a second site | One public place. The dashboard format already has the `own` flag | Export matches its field names; it adds two (`fix`, `human_reviewed`) and leaves `ai_ratings` and `met_standard` empty |
| 2 | Same stack: plain Python, run daily by GitHub Actions, then into the site's Postgres | Nothing new to learn or host | 12 sources and 29 reports are read in about 14 seconds |
| 3 | For self-reports, track how far the fix got instead of "Proportionate" | "Proportionate" needs the developer to credit the finding. A lab always credits itself | The study left company self-reports out |
| 4 | Every value needs an exact quote, checked by code | Stops invented evidence at the door | 0 missing quotes across 471 checks |
| 5 | Two coders, and splits go to a person | Averaging hides unclear rules | 3 of 29 severity labels are open for a person |
| 6 | Do not use one cheap model as the severity judge | It misses serious findings | Missed 15 of 60 (Haiku) and 24 of 60 (local Qwen). Either-one-flags still missed 9 of 60 |
| 7 | Keep three strong judges from three companies | They match the human labels, and it guards against a model favouring its maker | On the same 120: Gemini 3.1 missed 0 of 60, Sonnet 5 missed 2, GPT-5.5 missed 10 (over the limit alone). Their majority vote missed 0. Those are the study's own votes; when we ran the same three ourselves on 28 Dec, the majority missed 4 of 60 |
| 8 | Look for fixes on the lab's other pages, not just the report | Reports are not always updated | OpenAI's September training pause ended 1 Oct; the report page still reads as if it is on |
| 9 | Keep every version of every page | Wording changes without notice | The EIM-1 "original report" text no longer matches the 20 Dec copy |
| 10 | A page that cannot be read is an error, never "no result" | A quiet gap looks like a clean record | Found in our own collector: a compressed Google page was saved as garbled text and counted as read. Fixed, with a test |

## Where the fix fields come from

These are borrowed ideas, not a claim that the standards apply to AI labs.

- **Checking that a fix works** is a separate duty from making it in medical devices. The older US rule, 21 CFR 820.100(a)(4),
  required firms to verify or validate that a corrective action was effective. Since 2 Feb 2026 that sits under ISO 13485.
- **Open until shown closed** is how the US NTSB tracks its safety recommendations: each stays open until the Board votes to close it.
- **Verification as its own step** also appears in coordinated vulnerability disclosure, alongside ISO/IEC 29147 and 30111.
- **Reporting clock:** California's SB 53 gives developers 15 days from discovery to report a critical safety incident to the state.
  Most disclosures here would not meet that legal definition, so our time-to-disclose figure is a description, not a compliance test.

## Added 2 Jan 2027, building the automated tracker

| # | Decision | Why | Evidence |
|---|---|---|---|
| 8 | The pipeline covers all of 2026 by default, not just since the study's cutoff | Kunal's Run1 note sets the year as the scope. The cutoff belongs to the study we are extending, not to our own run | OpenAI's 9 cards from January to August were already downloaded and had simply never been read |
| 9 | A response may only be found in a document published **after** the finding's own card | Without that limit a finding matches its own card and the lab appears to have answered itself | A test fails if the limit is removed. For OpenAI, 31 of 38 outside findings have any later document at all |
| 10 | One pattern per lab for finding new cards, with named groups, and shared handling of dates and links | A date may be `2026-09-03` or `September 2026`, and a link may be a slug or a full address. Holding that in code rather than in each lab's entry means a new lab usually needs one line | Anthropic needed no new code: 14 of 14 cards matched, with no card added twice |
| 11 | A run is scheduled per lab, one at a time, and commits only what changed | The free judges throttle hard, and two runs writing the same records would clash | Running two model jobs at once on 31 Dec caused the rate-limit failures that left 727 findings unlabelled |

## Not built, on purpose

- No database or scheduler here. Those exist in Yunika's stack; add this as a step there once the team agrees.
