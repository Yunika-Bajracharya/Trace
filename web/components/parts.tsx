// Pieces used on more than one page. None of them needs the browser, so any page can use them.

import Link from "next/link";
import type { CSSProperties, ReactNode } from "react";
import { EVALUATOR_TYPES, ORDER, STATUS } from "@/core/config.ts";
import { answered, count, groupBy, isSignificant, keyResponses, responses, site, tally } from "@/core/data.ts";
import { day, daysBetween, showDate, showPeriod } from "@/core/dates.ts";
import { link, list, span, when } from "@/core/format.ts";
import { percent } from "@/core/insights.ts";
import type { Finding, Period, Status, Step } from "@/core/types.ts";

export const Glyph = ({ status }: { status: Status }) => (
  <svg className={`g c-${status}`} viewBox="0 0 18 18" aria-hidden="true">
    <circle className="ring" cx="9" cy="9" r="7" />
    {status === "ack" && <circle className="fill" cx="9" cy="9" r="2.6" />}
    {status === "partial" && <path className="fill" d="M9 2a7 7 0 0 1 0 14z" />}
    {status === "acted" && <circle className="fill" cx="9" cy="9" r="7" />}
  </svg>
);

export const Legend = ({ statuses = ORDER }: { statuses?: Status[] }) => (
  <div className="legend">{statuses.map(s => <span key={s}><Glyph status={s} />{STATUS[s].name}</span>)}</div>
);

export const PageHeading = ({ title, children }: { title: string; children?: ReactNode }) => (
  <div className="head"><h1>{title}</h1>{children && <p className="lede">{children}</p>}</div>
);
export const Heading = ({ title, children }: { title: string; children?: ReactNode }) => (
  <div className="head"><h2>{title}</h2>{children && <p className="soft">{children}</p>}</div>
);

/** A link to another site. Anything that is not a web address is shown as plain text. */
export const OutLink = ({ href, children }: { href: string; children: ReactNode }) =>
  /^https?:\/\//.test(href) ? <a href={href} target="_blank" rel="noopener">{children}</a> : <>{children}</>;

/** HTML typed into core/config.ts by the team. Never use it for text from the records. */
export const Html = ({ html }: { html: string }) => <span dangerouslySetInnerHTML={{ __html: html }} />;

export const FindingRow = ({ f }: { f: Finding }) => (
  <li><Link href={link.finding(f)}><Glyph status={f.status} />
    <div><h3>{f.headline}</h3>
      <p className="meta">{f.developer} · evaluated by {list(f.evaluators)} · {showDate(f.published)}{f.own && " · own evaluation"}{!isSignificant(f) && " · low risk"}</p></div>
    <p className={`state c-${f.status}`}><b>{STATUS[f.status].name}</b> <span>{when(f)}</span></p></Link></li>
);

type Groups = [string, Finding[]][];
/** One bar per group, split by status. scale: the count that fills the whole width. */
export function Bars({ groups, href, scale = Math.max(...groups.map(g => g[1].length)), say = rows => `${answered(rows)} of ${rows.length} with a response` }:
  { groups: Groups; href: (name: string) => string; scale?: number; say?: (rows: Finding[]) => string }) {
  return <div className="bars">{groups.map(([name, rows]) => {
    const label = tally(rows).map(([s, n]) => `${n} ${STATUS[s].name.toLowerCase()}`).join(", ");
    return <Link key={name} href={href(name)}><strong>{name}</strong>
      <span className="bar" role="img" aria-label={label} title={label}>{tally(rows).map(([s, n]) => n > 0 && <i key={s} className={`c-${s}`} style={{ width: `calc(${n / scale * 100}% - 2px)` }} />)}</span>
      <span className="n">{say(rows)}</span></Link>;
  })}</div>;
}

/** Findings from developers' own evaluations, on their own. Nothing when there are none. */
export function OwnEvaluations({ rows, period = "" }: { rows: Finding[]; period?: string }) {
  if (!rows.length) return null;
  return <section className="wrap"><Heading title="Developers' own evaluations">Significant-risk findings that developers identified in their own models and published themselves{period}. They are not included in the figures above, because a developer that publishes its own finding has already acknowledged it.</Heading>
    <Legend statuses={ORDER.filter(s => s !== "none")} />
    <Bars groups={groupBy(rows, f => [f.developer])} href={name => link.findings({ source: "own", developer: name })} say={r => `${count(r, "acted")} of ${r.length} with specific action`} /></section>;
}

/** Share of findings answered in time, one row per period, newest first. */
export const AnswerBars = ({ periods }: { periods: Period[] }) => (
  <ol className="answers">{periods.toReversed().map(p => <li key={p.from}><span>{showPeriod(p.from, p.to)}</span>
    <span className="track" aria-hidden="true"><i style={{ width: `${p.inTime.length / p.total * 100}%` }} /></span><b>{percent(p)}%</b><small>{p.inTime.length} of {p.total}</small></li>)}</ol>
);

/** The four-step summary at the top of a finding. */
export function Steps({ f }: { f: Finding }) {
  const replies = responses(f), named = replies.find(r => r.credits_finding);
  const action = replies.find(r => r.level === f.status && r.level !== "ack");
  const check = f.history.find(s => s.kind === "verification");
  const rows: [tone: string, title: string, text: string][] = [
    ["yes", "Finding published", showDate(f.published)],
    f.own ? ["yes", "Acknowledged by developer", "Published by the developer itself"]
      : named ? ["yes", "Acknowledged by developer", showDate(named.date)]
      : ["no", "Acknowledged by developer", replies.length ? "The response did not mention this finding" : "None identified"],
    action ? [f.status === "acted" ? "yes" : "part", "Action reported by developer", `${f.status === "acted" ? "Specific" : "Partial"} action, ${showDate(action.date)}`]
      : ["no", "Action reported by developer", replies.length || f.own ? "No action described" : "None identified"],
    check ? check.failed ? ["no", "Fix checked externally", "The evaluator could not verify it"] : ["part", "Fix checked externally", "Reported by the developer, not published by the evaluator"]
      : ["", "Fix checked externally", !replies.length ? "No fix to check" : isSignificant(f) ? "No public check on record" : "Not reviewed for low-risk findings"],
  ];
  return <ol className="steps">{rows.map(([tone, title, text]) => <li key={title} className={tone}><b>{title}</b><span>{text}</span></li>)}</ol>;
}

const dot = (name: string) => ({ "--dot": `var(${name})` }) as CSSProperties;

/** One finding from start to today, with each part explained. */
export function Example({ f }: { f: Finding }) {
  const replies = keyResponses(f);
  const points: { date: string; title: string; text: ReactNode; dot: string; end?: boolean }[] = [
    { date: f.published, title: "Finding published", text: `${list(f.evaluators)} reported a problem in a model developed by ${f.developer}.`, dot: "--ink" },
    ...replies.map((s, i) => ({ date: s.date, title: i ? "Further response" : "Developer response", text: <>Classified as <strong>{STATUS[s.level].name.toLowerCase()}</strong>. {STATUS[s.level].means}</>, dot: `--${s.level}` })),
    { date: site.as_of, title: "Current status", text: "The status is updated if the developer responds further. Until a developer responds, the red line continues.", dot: "--soft", end: true }];
  return <ol className="example" style={{ "--n": points.length } as CSSProperties}>{points.map((p, i) => <li key={i} className={`${i ? "" : "wait"}${p.end ? "end" : ""}`} style={dot(p.dot)}>
    {!i && <span className="gap">{span(daysBetween(p.date, points[1].date))} without a response</span>}
    <time dateTime={p.date}>{p.end && "Last checked "}{showDate(p.date)}</time><b>{p.title}</b><p>{p.text}</p></li>)}</ol>;
}

const Sources = ({ urls, first }: { urls: string[]; first: string }) => urls.length > 0 &&
  <p>{urls.map((u, i) => <span key={u}>{i > 0 && " · "}<OutLink href={u}>{i ? `Source ${i + 1}` : first}</OutLink></span>)}</p>;

function StepText({ f, s }: { f: Finding; s: Step }) {
  if (s.kind === "response" && s.level) return <><b>{f.developer}: {STATUS[s.level].name.toLowerCase()}</b><p>{STATUS[s.level].means}{!s.credits_finding && " The developer did not link this to the finding."}</p><Sources urls={s.sources} first="Read the developer's statement" /></>;
  return <><b>{s.who}</b>{s.binding && " (binding order)"}<p>{s.text}</p><Sources urls={s.sources} first="Source" /></>;
}

const RANK = { published: 0, response: 1, verification: 2, developer: 3, policy: 4, end: 5 };

/** The dated history. Handles any number of responses and steps, in any order. */
export function Timeline({ f }: { f: Finding }) {
  const quiet = f.status === "none", undated = f.history.filter(s => !s.date);
  const entries: { date: string; kind: keyof typeof RANK; dot: string; body: ReactNode }[] = [
    { date: f.published, kind: "published" as const, dot: "--ink", body: <><b>Finding published</b><p>{list(f.evaluators)}: <OutLink href={f.report.url}>{f.report.title}</OutLink></p></> },
    ...f.history.filter(s => s.date).map(s => ({ date: s.date!, kind: s.kind, dot: s.kind === "response" ? `--${s.level}` : s.kind === "policy" ? "--soft" : "--partial", body: <StepText f={f} s={s} /> })),
  ].sort((a, b) => day(a.date) - day(b.date) || RANK[a.kind] - RANK[b.kind]);
  entries.push({ date: site.as_of, kind: "end", dot: quiet ? "--none" : "--soft", body: <><b>{quiet ? "Last checked: no public response found" : "Last checked"}</b>{quiet && <p>The developer may have acted privately.</p>}</> });

  let waiting = false;
  const rows = entries.map((e, i) => {
    if (e.kind === "published") waiting = !(f.responded && day(f.responded) <= day(f.published));
    if (e.kind === "response") waiting = false;
    const next = entries[i + 1], days = next ? daysBetween(e.date, next.date) : 0;
    const about = next && (e.date.length < 10 || next.date.length < 10) ? "about " : "";
    const wait = waiting ? " wait" : "";
    return <Entry key={i} className={`${e.kind === "end" ? "end" : ""}${wait}`} date={e.date} dotName={e.dot} body={e.body}
      gap={days > 0 && <li className={`gap${wait}`} style={{ minHeight: Math.round(Math.min(120, 34 + days / 5)) }}><span /><span className="rail" /><p className="body">{about}{span(days)}{waiting && " without a public response"}</p></li>} />;
  });
  return <><ol className="time">{rows}</ol>{undated.length > 0 && <><h3>Undated entries</h3><ul className="log">{undated.map((s, i) => <li key={i}><span className="soft">Undated</span><div><StepText f={f} s={s} /></div></li>)}</ul></>}</>;
}
const Entry = ({ className, date, dotName, body, gap }: { className: string; date: string; dotName: string; body: ReactNode; gap: ReactNode }) => <>
  <li className={className} style={dot(dotName)}><time dateTime={date}>{showDate(date)}</time><span className="rail" /><div className="body">{body}</div></li>{gap}</>;

export const evaluatorNote = (name: string) => EVALUATOR_TYPES[site.evaluators[name]].one;
