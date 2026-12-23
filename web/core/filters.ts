// Every way to narrow the findings, shared by every page that has filters.
// To add a filter, add a line here. The dropdown, the shareable link and the matching all follow from it.

import { EVALUATOR_TYPES, ORDER, SEVERITY, STATUS } from "./config.ts";
import { evaluatorType, groupBy, isRecent, typesOf } from "./data.ts";
import type { EvaluatorType, Finding, Values } from "./types.ts";

export type Option = { value: string; text: string; group?: string };
type Filter = { label: string; all: string; options: (rows: Finding[]) => Option[]; test: (f: Finding, value: string) => boolean };

const names = (keysOf: (f: Finding) => string[]) => (rows: Finding[]) => groupBy(rows, keysOf).map(([name]) => ({ value: name, text: name }));
const types = Object.keys(EVALUATOR_TYPES) as EvaluatorType[];

export const FILTERS: Record<string, Filter> = {
  status: { label: "Status", all: "Any status", options: () => ORDER.map(s => ({ value: s, text: STATUS[s].name })), test: (f, v) => f.status === v },
  developer: { label: "Developer", all: "All developers", options: names(f => [f.developer]), test: (f, v) => f.developer === v },
  area: { label: "Risk area", all: "All risk areas", options: names(f => f.areas), test: (f, v) => f.areas.includes(v) },
  type: { label: "Evaluator type", all: "All types", options: () => types.map(t => ({ value: t, text: EVALUATOR_TYPES[t].many })), test: (f, v) => typesOf(f).some(t => t === v) },
  evaluator: { label: "Evaluator", all: "All evaluators", test: (f, v) => f.evaluators.includes(v),
    options: rows => { const all = names(f => f.evaluators)(rows); return types.flatMap(t => all.filter(o => evaluatorType(o.value) === t).map(o => ({ ...o, group: EVALUATOR_TYPES[t].many }))); } },
  severity: { label: "Severity", all: "Any severity", options: () => Object.entries(SEVERITY).map(([value, text]) => ({ value, text })), test: (f, v) => f.severity === v },
  source: { label: "Source", all: "Evaluations by others", options: () => [{ value: "own", text: "Developers' own evaluations" }, { value: "all", text: "Both" }], test: () => true }, // see bySource
  published: { label: "Publication date", all: "Any date", options: () => [{ value: "recent", text: "Last 12 months" }, { value: "older", text: "Earlier" }], test: (f, v) => isRecent(f) === (v === "recent") },
};

/** Own evaluations stay out of a list unless the reader asks for them. */
export const bySource = (f: Finding, source?: string) => source === "all" || f.own === (source === "own");
export const matches = (f: Finding, values: Values) => Object.entries(FILTERS).every(([key, x]) => !values[key] || x.test(f, values[key]));

/** The options that match something in rows. */
export const usable = (key: string, rows: Finding[]) => FILTERS[key].options(rows).filter(o => rows.some(f => FILTERS[key].test(f, o.value)));

/**
 * Apply the filters named in the address. keys: which FILTERS the page offers; one that can't narrow these rows is dropped.
 * An old link that no longer matches anything shows everything.
 */
export function narrow(all: Finding[], keys: string[], query: Values) {
  const useful = keys.filter(k => usable(k, all).length > 1);
  const values = Object.fromEntries(Object.entries(query).filter(([k, v]) => v && useful.includes(k)));
  const rows = all.filter(f => matches(f, values));
  return rows.length ? { useful, values, rows } : { useful, values: {}, rows: all };
}
