// Sentences that change with the data. Nothing here is typed in by hand: publish new records and the text follows.
// Each function returns plain text. tests/core.test.ts covers the wording.

import { ANSWER_DAYS, MIN_PER_PERIOD } from "./config.ts";
import { groupBy, significant, site } from "./data.ts";
import { addDays, showPeriod } from "./dates.ts";
import { plural } from "./format.ts";
import type { Finding, Period } from "./types.ts";

const SMALL_CHANGE = 5; // percentage points that still count as "about the same"
export const percent = (p: Period) => Math.round(p.inTime.length / p.total * 100);
const during = (p: Period) => `${p.from === p.to ? "in" : "from"} ${showPeriod(p.from, p.to)}`;

/** The headline number, what it means, and how it compares with the period before. */
export function answerSummary(periods: Period[]) {
  const now = periods.at(-1), before = periods.at(-2);
  if (!now) return { big: "", text: `No finding in this selection was published ${ANSWER_DAYS} or more days ago, so a response rate is not yet available.`, trend: "" };
  const n = now.inTime.length;
  if (now.total < MIN_PER_PERIOD) return { big: `${n} of ${now.total}`, trend: "",
    text: `significant-risk ${now.total === 1 ? "finding" : "findings"} published ${during(now)} received a public response within ${ANSWER_DAYS} days. The sample is too small to report a percentage or trend.` };
  const text = `of significant-risk findings published ${during(now)} received a public response within ${ANSWER_DAYS} days (${n} of ${now.total}).`;
  if (!before) return { big: `${percent(now)}%`, text, trend: "" };
  const change = percent(now) - percent(before), was = `${percent(before)}% for findings ${during(before)}`;
  return { big: `${percent(now)}%`, text, trend: Math.abs(change) < SMALL_CHANGE ? `Broadly unchanged from the previous period: ${was}.` : `${change > 0 ? "An increase" : "A decrease"} from ${was}.` };
}

/** What sits behind the latest number, so nobody reads too much into it. */
export function answerCaveat(periods: Period[]) {
  const now = periods.at(-1), n = now?.inTime.length;
  if (!now || !n) return "";
  const early = now.already === 0 ? "" : n === 1 ? "The one response was already public when the finding was published."
    : `${now.already === n ? `All ${n}` : `${now.already} of these ${n}`} responses were already public when the finding was published.`;
  const [name, rows] = groupBy(now.inTime, f => [f.developer])[0];
  const lead = n >= 5 && rows.length > n / 2 && rows.length < n ? `${name} accounted for ${rows.length} of the ${n}.` : "";
  return [early, lead].filter(Boolean).join(" ");
}

/** For the home page: how many findings without a response are so new that one may still come. Kept very short. */
export function stillEarly(rows: Finding[]) {
  const quiet = rows.filter(f => f.status === "none").length, young = rows.filter(f => f.status === "none" && f.published > addDays(site.as_of, -ANSWER_DAYS)).length;
  if (!young) return "";
  const which = quiet === 1 ? "It is" : young === quiet ? "All are" : `${young} ${young === 1 ? "is" : "are"}`;
  return `${which} under ${ANSWER_DAYS} days old`;
}

/** How many reported actions have any public record of someone else checking them. */
export function checkedSummary() {
  const acted = significant.filter(f => f.status === "partial" || f.status === "acted");
  const checked = acted.filter(f => f.history.some(s => s.kind === "verification")).length;
  return `Of ${plural(acted.length, "significant-risk finding")} where the developer reported an action, ${checked || "none"} ${checked > 1 ? "have" : "has"} a public record of an external check.`;
}
