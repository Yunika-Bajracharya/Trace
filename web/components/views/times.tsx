"use client";
// How long developers take to respond: the 90-day measure by period, then each recent finding as a line.

import { ANSWER_DAYS, MAX_PERIODS } from "@/core/config.ts";
import { answerPeriods, isRecent, significant, yearAgo } from "@/core/data.ts";
import { narrow } from "@/core/filters.ts";
import { answerCaveat, answerSummary } from "@/core/insights.ts";
import { FilterBar } from "../filter-bar.tsx";
import { Lines } from "../lines.tsx";
import { AnswerBars, Heading, Legend, PageHeading } from "../parts.tsx";
import { withQuery } from "../query.tsx";

export const TimesView = withQuery(function Times({ query }) {
  const { useful, values, rows } = narrow(significant, ["developer", "area", "type"], query);
  const periods = answerPeriods(rows), { big, text, trend } = answerSummary(periods), recent = rows.filter(isRecent);
  return <><section className="wrap"><PageHeading title="Response times">Every finding is measured over the same {ANSWER_DAYS} days, so that earlier and later periods can be compared. Any public response counts, including one that only acknowledges the finding.</PageHeading>
    <FilterBar rows={significant} {...{ useful, values }} showCounts={false} /></section>
  <div><section className="wrap answer"><div aria-live="polite">{big && <p className="big">{big}</p>}<p className="lede">{text}</p><p className="soft">{[trend, answerCaveat(periods)].filter(Boolean).join(" ")}</p></div>
      {periods.length > 1 && <div><h2>Response rate within {ANSWER_DAYS} days</h2><p className="soft">By publication date of the finding</p><AnswerBars periods={periods.slice(-MAX_PERIODS)} /></div>}</section>
    {recent.length > 0 && <section className="wrap"><Heading title="Findings from the last 12 months">Each line starts when a finding was published and ends when the developer first responded. Lines that reach the right edge have no public response.</Heading><Legend /><Lines rows={recent} from={yearAgo()} height={560} /></section>}</div></>;
});
