// Words, categories and settings. Most design and copy changes start here.

import type { EvaluatorType, Severity, Status } from "./types.ts";

export const SITE = {
  name: "Trace",
  tagline: "Trace: how AI developers respond to safety findings",
  description: "A public record of risks identified through evaluations of AI models, and of how each developer responds.",
  // A dark bar across the top of every page, for example "Preview: sample data". Empty hides it.
  notice: "",
  // "Research basis" at the end of the Methodology page. Empty hides it. HTML is allowed.
  credit: 'The initial version of Trace builds on <a href="https://kunalssingh.com/eval-response/">Do frontier AI developers act on third-party risk findings?</a> by Kunal Singh et al. (2026). The methodology and record continue to be expanded and revised.',
  // The About page. Empty ones show a marked gap on the page, so they can't be forgotten. HTML is allowed.
  people: "",
  funding: "",
  // Also turns on the "Report an error" link in the footer.
  contactEmail: "",
};

// The measure on the response times page: the share of significant-risk findings answered within this many days of publication.
export const ANSWER_DAYS = 90;
// Periods with fewer findings than this are joined to the next one, so one finding can't swing a percentage.
export const MIN_PER_PERIOD = 10;
// The response times page shows only the latest periods, so it never grows.
export const MAX_PERIODS = 5;

// "How to read a finding" uses a real finding that waited at least this many days for a response.
export const EXAMPLE_WAIT = 30;

// Weakest to strongest. The keys must match LEVELS in pipeline/publish.py; colours are in app/globals.css (.c-<key>).
export const STATUS: Record<Status, { name: string; means: string }> = {
  none: { name: "No public response found", means: "No public statement from the developer about this finding was identified." },
  ack: { name: "Acknowledged only", means: "The developer referred to the finding or the problem but described no action." },
  partial: { name: "Partially addressed", means: "The developer described an action that was limited, temporary or not clearly explained." },
  acted: { name: "Specific action reported", means: "The developer described a specific fix, safeguard or restriction to address the problem." },
};
// The keys must match the severity values in pipeline/publish.py.
export const SEVERITY: Record<Severity, string> = { significant: "Significant risk", low: "Low risk" };
export const SEVERITY_DOMAINS = [
  "Chemical, biological, radiological and nuclear (CBRN) uplift",
  "Offensive cyber capability",
  "Autonomy, self-replication, or automation of AI research and development",
  "Persuasion or societal harm at scale",
  "Deliberate deception or misalignment",
  "Failure of a deployed safeguard",
  "Compromised evaluation integrity",
  "Acute harm to an individual user",
];
export const ORDER = Object.keys(STATUS) as Status[];

// The keys must match EVALUATOR_TYPES in pipeline/publish.py.
export const EVALUATOR_TYPES: Record<EvaluatorType, { one: string; many: string }> = {
  government: { one: "Government institute", many: "Government institutes" },
  nonprofit: { one: "Nonprofit", many: "Nonprofits" },
  company: { one: "For-profit company", many: "For-profit companies" },
  university: { one: "University group", many: "University groups" },
  // A developer that makes AI models itself. Shown in filters as soon as a record uses it.
  developer: { one: "AI developer", many: "AI developers" },
};

// "Key terms" on the Methodology page, for readers new to the topic.
export const TERMS: Record<string, string> = {
  "AI model": "The system behind products such as ChatGPT, Claude or Gemini.",
  "Evaluation": "A structured test of what an AI model can do and how it behaves, including whether it can be misused.",
  "Developer": "The company or laboratory that builds an AI model and is responsible for it.",
  "Evaluator": "The organisation that carried out the evaluation, such as a government institute, a nonprofit, a university group or a company.",
  "Risk finding": "A specific problem or dangerous ability that an evaluation identified in an AI model. Also called a “finding” on this site.",
  "Significant risk": "A finding whose reported evidence meets at least one significant-risk threshold, as set out under Severity below.",
  "Low risk": "A finding whose reported evidence falls short of every significant-risk threshold.",
  "Safeguard": "A protection intended to stop a model from causing harm, such as refusing a dangerous request.",
  "Public response": "A statement in the developer's own public documents that addresses the finding.",
};
// The names must match the areas in the records. An area without an entry is left out of the list.
export const AREAS: Record<string, string> = {
  "Safeguard bypass": "Ways to make a model ignore its safety protections, often called jailbreaks.",
  "Deception and misalignment": "A model misleading people, or acting against its instructions or intended purpose.",
  "Cybersecurity": "A model's ability to find or exploit weaknesses in computer systems.",
  "Biological and chemical risk": "A model giving help that could contribute to biological or chemical harm.",
  "Autonomous action": "A model carrying out complex tasks with little human control, or acting beyond what it was allowed to do.",
  "Evaluation reliability": "Weaknesses in the tests and monitoring used to check AI models.",
  "User and societal harm": "Harm to a person using the model, or to society, from what it says or does.",
  "Manipulation and influence": "A model pressuring people, or producing content designed to change what they believe or do.",
};
