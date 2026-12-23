"use client";
// The home page, most important first: the answer, who responds, what changed. Everything covers the last 12 months.
// Anything that needs more explaining belongs on another page, linked from here.

import Link from "next/link";
import { Fragment } from "react";
import { ORDER, STATUS } from "@/core/config.ts";
import { count, groupBy, isRecent, longWaits, ownSignificant, significant, site, yearAgo } from "@/core/data.ts";
import { addDays, showDate } from "@/core/dates.ts";
import { narrow } from "@/core/filters.ts";
import { link, plural } from "@/core/format.ts";
import { stillEarly } from "@/core/insights.ts";
import type { Finding, Values } from "@/core/types.ts";
import { FilterPills } from "../filter-bar.tsx";
import { Bars, Heading, Legend, OwnEvaluations } from "../parts.tsx";
import { withQuery } from "../query.tsx";
import { Squares } from "../squares.tsx";
import { Traces } from "../traces.tsx";

const TOP_DEVELOPERS = 5, NEWS_ITEMS = 5;

const PURPOSE = "Tracking how AI developers respond to risk findings";

/** What Trace is and what it is for. The words ease in one after another and the light drifts slowly: see "Motion" in globals.css. */
const Purpose = ({ recent }: { recent: Finding[] }) => <section className="hero"><span className="light" aria-hidden="true" /><div className="wrap">
  <h1>{PURPOSE.split(" ").map((word, i) => <Fragment key={i}>{i > 0 && " "}<span style={{ animationDelay: `${i * 55}ms` }}>{word}</span></Fragment>)}</h1>

  <p className="lede">Trace is a public record of significant risks found in evaluations of AI models. It shows whether each developer responded, what it did and when.</p>
  <p className="more"><Link href="/findings">View risk findings</Link></p></div>
  <Traces rows={recent} /></section>;
<> <br /> <br /> </>
/** The question the site answers, then the answer: one row of squares per type of response. The filters change this section only. Keep the words here to a minimum. */
const Answer = withQuery(function Answer({ query }) {
  const { useful, values, rows } = narrow(significant, ["developer", "area", "type"], query);
  const year = significant.filter(isRecent), recent = rows.filter(isRecent), total = recent.length, note = stillEarly(recent);
  return <section className="wrap answer-home"><div className="answer-top">
    <div><h2>Do developers respond publicly?</h2>
      <p className="soft">Significant-risk findings, {showDate(addDays(yearAgo(), 1))} to {showDate(site.as_of)}</p></div>
    <FilterPills any={{ type: "All evaluators" }} rows={significant} {...{ useful, values }} /></div>
    <ul className="answer-rows">{ORDER.map((s, i) => <li key={s} className={`c-${s}`}>
      <Link href={link.findings({ ...values, status: s, published: "recent" })}><b>{count(recent, s)}{i === 0 && total > 0 && <i><span className="sr"> of </span><span aria-hidden="true">/</span>{total}</i>}</b><strong>{STATUS[s].name}</strong></Link>
      <div><Squares rows={year.filter(f => f.status === s)} on={recent} />{s === "none" && note && <p className="soft">{note}</p>}</div></li>)}</ul>
    {total < year.length && <p className="soft grey-note">Grey squares are outside your selection.</p>}
    <More {...{ rows, values }} /></section>;
});

/** Where to go for what the opening leaves out. */
function More({ rows, values }: { rows: Finding[]; values: Values }) {
  const old = longWaits(rows).length, filtered = Object.keys(values).length > 0;
  return <ul className="next">{old > 0 && <li><Link href={filtered ? link.findings({ ...values, status: "none", published: "older" }) : "/findings/unanswered"}>{plural(old, "older finding")}</Link> without a response</li>}
    <li><Link href="/methodology#statuses">What each response type means</Link></li></ul>;
}

function Developers({ recent }: { recent: Finding[] }) {
  const groups = groupBy(recent, f => [f.developer]);
  if (groups.length < 2) return null;
  return <section className="wrap"><Heading title="Responses by developer">Significant-risk findings from the last 12 months. A longer bar indicates more findings on record, not a lower level of safety, as some developers are evaluated far more often.</Heading>
    <Legend /><Bars groups={groups.slice(0, TOP_DEVELOPERS)} href={name => link.developer(name)} />
    <div className="actions"><Link className="btn" href="/developers">View all developers</Link></div></section>;
}

/** Newest dated steps: findings published, developer responses, government action. One line per source per day. */
function News({ rows }: { rows: Finding[] }) {
  const groups = new Map<string, { date: string; who: string; what: string; f: Finding; others: number }>();
  const add = (date: string | null, who: string, what: string, f: Finding) => {
    if (date?.length !== 10) return;
    const key = [date, who, what].join("|"), same = groups.get(key);
    if (same) same.others++; else groups.set(key, { date, who, what, f, others: 0 });
  };
  for (const f of rows) {
    add(f.published, f.evaluators[0], "published a finding", f);
    for (const s of f.history) if (s.kind === "response" && s.level) add(s.date, f.developer, STATUS[s.level].name.toLowerCase(), f); else add(s.date, s.who!, s.text!, f);
  }
  const items = [...groups.values()].sort((a, b) => b.date.localeCompare(a.date)).slice(0, NEWS_ITEMS);
  return <section className="wrap"><Heading title="Latest updates" /><ol className="log">{items.map(n => <li key={n.date + n.who + n.what}><time dateTime={n.date}>{showDate(n.date)}</time><div>
    <p><strong>{n.who}:</strong> {n.what}</p><p><Link href={link.finding(n.f)}>{n.f.headline}</Link>{n.others > 0 && <span className="soft"> and {plural(n.others, "other")}</span>}</p></div></li>)}</ol></section>;
}

export function HomeView() {
  return <div className="home"><Purpose recent={significant.filter(isRecent)} /><Answer /><Developers recent={significant.filter(isRecent)} />
    <OwnEvaluations rows={ownSignificant.filter(isRecent)} period=" in the last 12 months" /><News rows={significant} /></div>;
}
