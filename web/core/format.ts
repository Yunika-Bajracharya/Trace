// Small helpers for text and links.

import { site } from "./data.ts";
import { daysBetween } from "./dates.ts";
import type { Finding, Values } from "./types.ts";

export const list = (a: string[]) => a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a.at(-1);
export const plural = (n: number, word: string) => `${n} ${word}${n === 1 ? "" : "s"}`;
export const span = (n: number) => n < 60 ? plural(n, "day") : n < 730 ? `${Math.round(n / 30.44)} months` : `${(n / 365.25).toFixed(1).replace(".0", "")} years`;

/** The part of an address that names an organisation: "Alibaba (Qwen)" becomes "alibaba-qwen". */
export const slug = (name: string) => name.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
export const address = (path: string, filters: Values = {}) => path + (Object.keys(filters).length ? "?" + new URLSearchParams(filters) : "");
export const link = {
  finding: (f: Finding) => `/findings/${encodeURIComponent(f.id)}`,
  developer: (name: string, filters?: Values) => address(`/developers/${slug(name)}`, filters),
  evaluator: (name: string, filters?: Values) => address(`/evaluators/${slug(name)}`, filters),
  findings: (filters?: Values) => address("/findings", filters),
};

/** How long the finding took to reach its current status, or how long it has waited. */
export function when(f: Finding) {
  if (!f.status_date) return `after ${span(daysBetween(f.published, site.as_of))}`;
  const n = daysBetween(f.published, f.status_date);
  return n === 0 ? "on the same day" : n < 0 ? `${span(-n)} before publication` : `after ${span(n)}`;
}
