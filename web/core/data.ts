// The published records, and answers to questions about them. Pages never read the file directly.
// To move to a live API later, change where load() gets its record and nothing else.

import { ANSWER_DAYS, EXAMPLE_WAIT, MIN_PER_PERIOD, ORDER } from "./config.ts";
import { addDays, daysBetween } from "./dates.ts";
import type { EvaluatorType, Finding, Period, Published, Response, Site, Status } from "./types.ts";
import published from "../data/trace.json" with { type: "json" };

// significant: what every main figure counts. ownSignificant: significant-risk findings from a developer's own evaluation, always shown separately.
export let site: Site, findings: Finding[], significant: Finding[], ownSignificant: Finding[];

/** Runs once with the published file. Tests call it with their own records. */
export function load(record: Published) {
  ({ findings, ...site } = record);
  significant = findings.filter(f => isSignificant(f) && !f.own);
  ownSignificant = findings.filter(f => isSignificant(f) && f.own);
}

export const isSignificant = (f: Finding) => f.severity === "significant";
export const byId = (id: string) => findings.find(f => f.id === id);
export const responses = (f: Finding) => f.history.filter((s): s is Response => s.kind === "response").sort((a, b) => a.date.localeCompare(b.date));
export const evaluatorType = (name: string): EvaluatorType | undefined => site.evaluators[name];
export const typesOf = (f: Finding) => [...new Set(f.evaluators.map(n => site.evaluators[n]))];

export const count = (rows: Finding[], status: Status) => rows.filter(f => f.status === status).length;
export const answered = (rows: Finding[]) => rows.length - count(rows, "none");
export const tally = (rows: Finding[]) => ORDER.map(s => [s, count(rows, s)] as const);

// Recent means published in the 12 months before the record was last updated.
export const yearAgo = () => `${+site.as_of.slice(0, 4) - 1}${site.as_of.slice(4)}`;
export const isRecent = (f: Finding) => f.published > yearAgo();
/** Significant-risk findings with no response more than a year after publication, longest wait first. */
export const longWaits = (rows = significant) => rows.filter(f => f.status === "none" && !isRecent(f)).reverse();

/** Response steps worth showing in the example: the first, and the later one that raised the status, if any. */
export const keyResponses = (f: Finding) => responses(f).filter((s, i, all) => i === 0 || (s.date === f.status_date && s.date > all[0].date && s.level === f.status));
/**
 * The finding used to explain how to read one. It has to show a wait, so the response came EXAMPLE_WAIT days or more later.
 * Prefers one with a second step, then one where the developer credited the finding, then the strongest response, then the newest.
 */
export function exampleFinding(rows = significant): Finding | undefined {
  const score = (f: Finding) => [keyResponses(f).length, +responses(f).some(s => s.credits_finding), ORDER.indexOf(f.status)];
  const better = (a: Finding, b: Finding) => { const x = score(a), y = score(b), i = x.findIndex((v, n) => v !== y[n]); return i < 0 ? b.published.localeCompare(a.published) : y[i] - x[i]; };
  return rows.filter(f => f.responded && daysBetween(f.published, f.responded) >= EXAMPLE_WAIT).sort(better)[0];
}

type Half = { from: string; to: string; rows: Finding[] };
/**
 * How many significant-risk findings were answered within ANSWER_DAYS, by half-year of publication, oldest first.
 * Findings younger than ANSWER_DAYS are left out, because their time isn't up. Each finding gets the same
 * number of days, so old and new periods can be compared.
 */
export function answerPeriods(rows = significant): Period[] {
  const last = addDays(site.as_of, -ANSWER_DAYS), halves = new Map<string, Half>();
  for (const f of rows.filter(f => f.published <= last).sort((a, b) => a.published.localeCompare(b.published))) {
    const year = f.published.slice(0, 4), first = f.published.slice(5, 7) < "07";
    const key = year + (first ? "-01" : "-07");
    if (!halves.has(key)) halves.set(key, { from: key, to: year + (first ? "-06" : "-12"), rows: [] });
    halves.get(key)!.rows.push(f);
  }
  const periods: Half[] = [];
  for (const h of halves.values()) {
    const open = periods.at(-1);
    if (open && open.rows.length < MIN_PER_PERIOD) Object.assign(open, { to: h.to, rows: [...open.rows, ...h.rows] });
    else periods.push(h);
  }
  if (periods.length > 1 && periods.at(-1)!.rows.length < MIN_PER_PERIOD) {
    const small = periods.pop()!, last = periods.at(-1)!;
    Object.assign(last, { to: small.to, rows: [...last.rows, ...small.rows] });
  }
  return periods.map(p => {
    const inTime = p.rows.filter(f => f.responded && daysBetween(f.published, f.responded) <= ANSWER_DAYS);
    const already = inTime.filter(f => f.responded! <= f.published).length;
    return { from: p.from > site.since ? p.from : site.since, to: p.to < last.slice(0, 7) ? p.to : last.slice(0, 7), total: p.rows.length, inTime, already, after: inTime.length - already };
  });
}

/** Group rows under each key that keysOf(row) returns. Biggest group first. */
export function groupBy(rows: Finding[], keysOf: (f: Finding) => string[]): [string, Finding[]][] {
  const groups = new Map<string, Finding[]>();
  for (const f of rows) for (const k of keysOf(f)) groups.has(k) ? groups.get(k)!.push(f) : groups.set(k, [f]);
  return [...groups].sort((a, b) => b[1].length - a[1].length || a[0].localeCompare(b[0]));
}

load(published as unknown as Published);
