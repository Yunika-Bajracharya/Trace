import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import { CopyCitation } from "@/components/copy-citation.tsx";
import { FindingRow, Glyph, Heading, OutLink, Steps, Timeline } from "@/components/parts.tsx";
import { SEVERITY, SITE, STATUS } from "@/core/config.ts";
import { byId, findings, isSignificant, site } from "@/core/data.ts";
import { daysBetween, showDate } from "@/core/dates.ts";
import { link, span, when } from "@/core/format.ts";
import { textOf } from "@/core/texts.ts";
import type { Finding } from "@/core/types.ts";

type Props = { params: Promise<{ id: string }> };
const find = async ({ params }: Props) => byId(decodeURIComponent((await params).id))!;

export const dynamicParams = false; // anything else is "Page not found"
export const generateStaticParams = () => findings.map(f => ({ id: f.id }));
export async function generateMetadata(props: Props): Promise<Metadata> { const f = await find(props); return { title: f.headline, description: verdict(f) }; }

const VERDICT = { ack: "acknowledged this finding but described no action", partial: "described an action that partially addresses this finding", acted: "reported a specific action to address this finding" };
const OWN = { ack: "It described no action", partial: "It described an action that partially addresses the finding", acted: "It reported a specific action to address the finding" };
function verdict(f: Finding) {
  if (f.status === "none") return `No public response from ${f.developer} identified as of ${showDate(site.as_of)}, ${span(daysBetween(f.published, site.as_of))} after the finding was published.`;
  return f.own ? `${f.developer} identified this in its own evaluation and published it. ${OWN[f.status]}.` : `${f.developer} ${VERDICT[f.status]}, ${when(f)}.`;
}

/** One link per news site. */
function coverage(urls: string[]) {
  const sites = new Map<string, string>();
  for (const u of urls) { const host = URL.parse(u)?.hostname.replace(/^www\./, ""); if (host && !sites.has(host)) sites.set(host, u); }
  return [...sites];
}

const Fact = ({ label, children }: { label: string; children: ReactNode }) => <div><dt>{label}</dt><dd>{children}</dd></div>;
const commas = (items: ReactNode[]) => items.flatMap((x, i) => i ? [", ", x] : [x]);

export default async function Page(props: Props) {
  const f = await find(props), same = findings.filter(o => o.report.id === f.report.id && o !== f), press = coverage(f.coverage), { text, quote } = textOf(f.id);
  return <div className="detail"><div className="wrap crumb"><Link href="/findings">Risk findings</Link> / <Link href={link.developer(f.developer)}>{f.developer}</Link></div>
  <section className="wrap record"><h1>{f.headline}</h1><p className="verdict"><Glyph status={f.status} /><span>{verdict(f)}</span></p><Steps f={f} /></section>
  <section className="wrap two"><div><div className="full-text"><Heading title="Finding" /><p>{text}</p>
    <figure><figcaption>Supporting quote</figcaption><blockquote cite={f.report.url}>{quote}</blockquote><p className="soft">From <OutLink href={f.report.url}>{f.report.title}</OutLink></p></figure></div>
    <Heading title="History" /><Timeline f={f} /></div>
  <aside><Heading title="About this finding" /><dl className="facts">
    <Fact label="Developer"><Link href={link.developer(f.developer)}>{f.developer}</Link></Fact>
    <Fact label="Model or system">{f.models}</Fact>
    <Fact label={f.evaluators.length > 1 ? "Evaluators" : "Evaluator"}>{commas(f.evaluators.map(t => <Link key={t} href={link.evaluator(t)}>{t}</Link>))}</Fact>
    <Fact label="Risk area">{f.areas.join(", ")}</Fact>
    <Fact label="Severity">{SEVERITY[f.severity]}</Fact>
    <Fact label="Timing of evaluation">{f.access}</Fact>
    {f.own ? <Fact label="Source">The developer&apos;s own evaluation. Not included in the main figures.</Fact> : isSignificant(f) && <Fact label="Response standard met">{f.met_standard ? "Yes" : "No"}. <Link href="/methodology#responses">View the standard</Link></Fact>}
    {press.length > 0 && <Fact label="Media coverage">{commas(press.map(([host, u]) => <OutLink key={u} href={u}>{host}</OutLink>))}</Fact>}
    <Fact label="Record ID">{f.id}</Fact></dl>
    <p className="soft aside-note">The headline is a plain-language summary by Trace. Full results are in the original report.</p>
    <div className="actions"><a className="btn" href={f.report.url} target="_blank" rel="noopener">Read the original report</a>
      <CopyCitation text={`${SITE.name}, record ${f.id}: “${f.headline}”. Status as of ${showDate(site.as_of)}: ${STATUS[f.status].name.toLowerCase()}.`} /></div></aside></section>
  {same.length > 0 && <section className="wrap"><Heading title="From the same report" /><ul className="list">{same.map(o => <FindingRow key={o.id} f={o} />)}</ul></section>}</div>;
}
