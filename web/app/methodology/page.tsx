import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import { Example, Glyph, Html } from "@/components/parts.tsx";
import { Toggle } from "@/components/toggle.tsx";
import { ANSWER_DAYS, AREAS, ORDER, SEVERITY_DOMAINS, SITE, STATUS, TERMS } from "@/core/config.ts";
import { exampleFinding, findings, ownSignificant, significant, site } from "@/core/data.ts";
import { showDate } from "@/core/dates.ts";
import { link, plural } from "@/core/format.ts";
import { checkedSummary } from "@/core/insights.ts";

export const metadata: Metadata = { title: "Methodology", description: "How Trace selects and classifies risk findings, which responses qualify, and the limitations of the record." };

/** A real finding, explained. */
function HowToRead() {
  const f = exampleFinding();
  return f && <div className="reading"><h2 id="reading">How to read a finding</h2><p className="soft">Example: “{f.headline}”</p><Example f={f} />
    <div className="actions"><Link className="btn" href={link.finding(f)}>View this finding</Link></div></div>;
}

const Definitions = ({ entries }: { entries: [string, string][] }) => <dl className="uses">{entries.map(([name, text]) => <div key={name}><dt>{name}</dt><dd>{text}</dd></div>)}</dl>;
const Funnel = ({ n, children }: { n: number; children: ReactNode }) => <div><p><b>{n.toLocaleString("en")}</b> {children}</p><i style={{ width: `${n / site.screened.findings * 100}%` }} /></div>;

export default function Page() {
  const met = significant.filter(f => f.met_standard).length, missed = significant.length - met;
  return <section className="wrap"><div className="prose"><h1>Methodology</h1>
    <p className="lede">Trace continuously reviews published evaluations of AI models and monitors the public record for each developer's response. <Link href="/about">About the project</Link></p>
    </div><HowToRead /><div className="prose"><h2>Definitions</h2>
    <Toggle title="Key terms" id="terms"><Definitions entries={Object.entries(TERMS)} /></Toggle>
    <Toggle title="Risk areas explained"><Definitions entries={Object.entries(AREAS).filter(([name]) => findings.some(f => f.areas.includes(name)))} /></Toggle>
    <h2>Selection of findings</h2>
    <div className="funnel"><Funnel n={site.screened.findings}>findings reviewed to date, from {site.screened.reports} reports published since {showDate(site.since)}</Funnel>
      <Funnel n={findings.filter(f => !f.own).length}>name a developer and describe a problem it could address</Funnel>
      <Funnel n={significant.length}>are classified as significant risk and form the basis of the main figures</Funnel></div>
    <h2 id="updates">Updates to the record</h2>
    <p>New findings are added as evaluations are published. Every finding stays under review: open findings are checked again on a schedule, and when the developer publishes a new model report or safety document. If a response appears, it is added to the history with its date and the status changes. Earlier entries are never removed.</p>
    <p>“Last checked” on each finding shows how current its status is.</p>
    <h2 id="statuses">Status definitions</h2>
    <dl className="statuses">{ORDER.map(s => <div key={s}><dt><Glyph status={s} /> {STATUS[s].name}</dt><dd>{STATUS[s].means}</dd></div>)}</dl>
    <h2 id="severity">Severity</h2>
    <p>A finding is classified as <strong>significant risk</strong> when its reported evidence meets at least one significant-risk threshold across eight domains:</p>
    <ul>{SEVERITY_DOMAINS.map(d => <li key={d}>{d}</li>)}</ul>
    <p>All remaining findings are classified as <strong>low risk</strong>. The domains draw on the thresholds that AI developers publish in their own safety frameworks, with further criteria for failures that those frameworks do not cover.</p>
    <h2 id="responses">Qualifying responses</h2>
    <p>Only the developer's own public documents qualify: news posts, model reports, safety pages and official accounts. Media reports and statements by the evaluator do not.</p>
    <p>We also apply a response standard. For a significant-risk finding, the developer must report a specific action and credit the finding or the evaluator. To date, this standard has been met for {met} of the {significant.length} significant-risk findings. For the other {missed} ({(missed / significant.length * 100).toFixed(1)}%), the response fell short of the standard or no response has been identified.</p>
    <h2 id="own">Developers' own evaluations</h2>
    <p>When a developer identifies a problem in its own model and publishes it, the developer has already acknowledged it. Counting these with other findings would make developers appear more responsive than they are, so they are shown separately and are not included in the main figures. This applies only when the developer is the sole evaluator. {ownSignificant.length ? `The record contains ${plural(ownSignificant.length, "significant-risk finding")} of this kind.` : "The record does not currently contain any."}</p>
    <h2>The {ANSWER_DAYS}-day measure</h2>
    <p>Older findings have had more time to receive a response, so comparing simple totals would be unfair to newer ones. The <Link href="/response-times">response times</Link> page therefore measures every finding over the same {ANSWER_DAYS} days. Any public response counts, including one that only acknowledges the finding. A later response does not change this measure, but it does update the finding's status.</p>
    <p>The home page covers the last 12 months, so that it reflects current developer practice. Older findings remain on the record, and those still without a response are <Link href="/findings/unanswered">listed separately</Link>.</p>
    <h2 id="limitations">Limitations</h2>
    <ul><li><strong>Private action.</strong> A developer may have resolved a problem without disclosing it.</li>
      <li><strong>Effectiveness of fixes.</strong> The record does not show whether a fix worked. {checkedSummary()}</li>
      <li><strong>Missing dates.</strong> Where a developer acknowledged a finding and acted on it at different times, the record may include only one of the dates.</li>
      <li><strong>Language.</strong> Only reports in English are included. This may particularly affect developers outside the US and UK.</li>
      <li><strong>Comparisons between developers.</strong> The number of findings does not indicate which developer is safer. Developers that are evaluated more often, or that share access with evaluators, have more findings on record.</li></ul>
    <h2>Use of AI</h2>
    <p>AI models are used to support the severity classification of findings and to write the short headlines. Every record links to the original report so that both can be verified.</p>
    {SITE.credit && <><h2 id="research">Research basis</h2><p><Html html={SITE.credit} /></p></>}</div></section>;
}
