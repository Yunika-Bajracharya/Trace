// The shape of data/trace.json, which pipeline/publish.py writes.

export type Status = "none" | "ack" | "partial" | "acted";
export type Severity = "significant" | "low";
export type EvaluatorType = "government" | "nonprofit" | "company" | "university" | "developer";

export type Step = {
  date: string | null; // YYYY-MM-DD, YYYY-MM or YYYY. A response always has a full date.
  kind: "response" | "developer" | "policy" | "verification";
  sources: string[];
  level?: Exclude<Status, "none">; // responses only
  credits_finding?: boolean;
  meets_standard?: boolean;
  who?: string; // every other kind
  text?: string;
  binding?: boolean;
  failed?: boolean;
};
export type Response = Step & { kind: "response"; date: string; level: Exclude<Status, "none"> };

export type Finding = {
  id: string; headline: string; developer: string; evaluators: string[]; published: string; severity: Severity;
  areas: string[]; models: string; access: string; report: { id: string; title: string; url: string };
  coverage: string[]; history: Step[];
  own: boolean; status: Status; status_date: string | null; responded: string | null; met_standard: boolean;
};
export type Site = { as_of: string; since: string; screened: { findings: number; reports: number }; evaluators: Record<string, EvaluatorType> };
export type Published = Site & { findings: Finding[] };

export type Period = { from: string; to: string; total: number; inTime: Finding[]; already: number; after: number };
/** Chosen filters, as they appear in the address: { developer: "OpenAI", status: "none" }. */
export type Values = Record<string, string>;
