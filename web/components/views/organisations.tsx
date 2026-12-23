"use client";
// The Developers and Evaluators lists, and the page for one developer or evaluator.

import Link from "next/link";
import { EVALUATOR_TYPES } from "@/core/config.ts";
import { answered, evaluatorType, findings, groupBy, isSignificant, ownSignificant, significant, site } from "@/core/data.ts";
import { daysBetween } from "@/core/dates.ts";
import { matches, narrow } from "@/core/filters.ts";
import { link, plural } from "@/core/format.ts";
import type { EvaluatorType, Finding } from "@/core/types.ts";
import { FilterBar } from "../filter-bar.tsx";
import { FindingList } from "../finding-list.tsx";
import { Lines } from "../lines.tsx";
import { Bars, evaluatorNote, Heading, Legend, OwnEvaluations, PageHeading } from "../parts.tsx";
import { withQuery } from "../query.tsx";

export const DevelopersView = withQuery(function Developers({ query }) {
  const { useful, values, rows } = narrow(significant, ["area", "type", "published"], query);
  return <><section className="wrap"><PageHeading title="Developers">Select a developer to view its findings and public responses. Bars show significant-risk findings; a longer bar indicates more findings on record, not a lower level of safety. <Link href="/response-times">View response times</Link></PageHeading>
    <FilterBar rows={significant} {...{ useful, values }} />
    <div className="under"><Legend /><Bars groups={groupBy(rows, f => [f.developer])} href={name => link.developer(name, values)} /></div></section>
    <OwnEvaluations rows={ownSignificant.filter(f => matches(f, values))} /></>;
});

export const EvaluatorsView = withQuery(function Evaluators({ query }) {
  const { useful, values, rows } = narrow(significant, ["type", "developer", "area", "published"], query);
  const { type: picked, ...others } = values, all = groupBy(rows, f => f.evaluators);
  return <section className="wrap"><PageHeading title="Evaluators">Select an evaluator to view its published findings and the responses received. Bars show significant-risk findings; a joint evaluation counts for each participating evaluator.</PageHeading>
    <FilterBar rows={significant} {...{ useful, values }} />
    <div className="under"><Legend /><div>{(Object.keys(EVALUATOR_TYPES) as EvaluatorType[]).filter(t => !picked || t === picked).map(t => {
      const groups = all.filter(([name]) => evaluatorType(name) === t), mine = rows.filter(f => f.evaluators.some(n => evaluatorType(n) === t));
      return groups.length > 0 && <div className="group" key={t}><h2>{EVALUATOR_TYPES[t].many}</h2><p className="soft">{answered(mine)} of {plural(mine.length, "significant-risk finding")} received a public response. <Link href={link.findings({ ...others, type: t })}>View findings</Link></p>
        <Bars groups={groups} href={name => link.evaluator(name, others)} scale={all[0][1].length} /></div>;
    })}</div></div></section>;
});

/** What the record shows overall. The filters below it do not change this. */
function summary(all: Finding[], own: Finding[], intro: string) {
  const rows = all.filter(isSignificant), low = all.length - rows.length, got = answered(rows);
  const later = rows.filter(f => f.responded && daysBetween(f.published, f.responded) > 0).length, met = rows.filter(f => f.met_standard).length;
  return [
    rows.length ? `${intro} ${plural(rows.length, "significant-risk finding")}. ${got ? "A" : "No"} public developer response was identified${got ? ` for ${got}, and ${met || "none"} met our standard for a specific response that credits the finding` : ""}.` : all.length ? "No significant-risk findings on record." : "",
    later && (got === 1 ? "The response came after publication." : `Of the ${got} responses, ${later} came after publication${later < got ? "; the others were already public when the finding was published" : ""}.`),
    low && `There ${low === 1 ? "is" : "are"} also ${plural(low, "low-risk finding")}, listed below.`,
    own.length && `${plural(own.length, "finding")} from the developer's own evaluations ${own.length === 1 ? "is" : "are"} listed separately.`,
  ].filter(Boolean).join(" ");
}

export const OrganisationView = withQuery(function Organisation({ name, role, query }: { name: string; role: "developer" | "evaluator"; query: Record<string, string> }) {
  const is = role === "developer", every = findings.filter(f => is ? f.developer === name : f.evaluators.includes(name));
  const all = every.filter(f => !f.own), own = every.filter(f => f.own), few = all.filter(isSignificant).length, type = site.evaluators[name];
  const { useful, values, rows } = narrow(every, ["status", is ? "evaluator" : "developer", "area", "type", "published", "severity"], query);
  const others = rows.filter(f => !f.own), mine = rows.filter(f => f.own), lines = others.filter(isSignificant), key = JSON.stringify(values);
  return <><div className="wrap crumb">{is ? <Link href="/developers">Developers</Link> : <><Link href="/evaluators">Evaluators</Link> / <Link href={`/evaluators?type=${type}`}>{EVALUATOR_TYPES[type].many}</Link></>}</div>
  <section className="wrap record"><h1>{name}</h1>{!is && <p className="soft record-note">{evaluatorNote(name)}</p>}
    <p className="lede">{summary(all, own, is ? "Evaluators have published" : "Published")}</p>
    {few > 0 && few < 10 && <p className="soft record-note">This sample is small, so percentages should not be used for comparison.</p>}
    <FilterBar rows={every} {...{ useful, values }} /></section>
  <div>{others.length > 0 && <section className="wrap"><div className="head"><h2>{own.length ? "Findings from evaluations by others" : "Findings"}</h2><p className="soft" aria-live="polite">{Object.keys(values).length ? `${others.length} of ${plural(all.length, "finding")} match the filters` : plural(all.length, "finding")}, newest first.</p></div><FindingList key={key} rows={others} size={10} /></section>}
    {mine.length > 0 && <section className="wrap"><Heading title="Findings from the developer's own evaluations">Identified and published by the developer itself. Not included in the figures above.</Heading><FindingList key={key} rows={mine} size={10} /></section>}
    {lines.length > 2 && <section className="wrap"><Heading title="Time to response">Each line represents one significant-risk finding, from publication to first response. Lines that reach the right edge have no public response.</Heading><Legend /><Lines rows={lines} /></section>}</div></>;
});
