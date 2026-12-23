import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import { Html } from "@/components/parts.tsx";
import { SITE } from "@/core/config.ts";
import { link } from "@/core/format.ts";

export const metadata: Metadata = {
  title: "About",
  description: "Why Trace exists, how to use it, and who runs it.",
};

/** Text from core/config.ts, or a visible gap that says what is missing. */
const Fill = ({ html, missing }: { html: string; missing: string }) =>
  html ? (
    <Html html={html} />
  ) : (
    <span className="blank">To be completed: {missing}</span>
  );

// What people can do with the record: [use, who, how, where to start].
const USES: [use: string, who: string, how: string, start: ReactNode][] = [
  [
    "Base policy on concrete evidence",
    "Policymakers",
    "Draw on public evidence of which risks have been found, and what followed, when drafting transparency, incident-reporting or evaluation rules.",
    <Link href={link.findings({ status: "none" })}>
      Findings with no public response
    </Link>,
  ],
  [
    "Report on AI with verifiable sources",
    "Journalists",
    "See the most significant findings about a model and how its developer responded, with dates and original sources for both.",
    <Link href="/developers">Find a developer</Link>,
  ],
  [
    "Check whether an evaluation led to change",
    "Evaluators and AI safety institutes",
    "Follow what happened after a finding was published, and see which kinds of finding tend to receive a response.",
    <Link href="/evaluators">Find an evaluator</Link>,
  ],
  [
    "Make the case for a response",
    "Safety teams at AI developers",
    "Point to a public record, and to how other developers handled similar findings, when arguing for action internally.",
    <Link href={link.findings({ status: "acted" })}>
      Findings that led to specific action
    </Link>,
  ],
  [
    "Study how developer behaviour changes",
    "Researchers",
    "Compare response rates and response times across risk areas, evaluators and periods, using open data.",
    <>
      <Link href="/response-times">Response times</Link> or{" "}
      <a href="/data/trace.json" download>
        download the dataset
      </a>
    </>,
  ],
  [
    "Understand the AI products you use",
    "General public",
    "Look up the developer behind a product to see which risks have been identified in its models and whether it has addressed them publicly.",
    <Link href="/methodology#reading">How to read a finding</Link>,
  ],
];

export default function Page() {
  const email =
    SITE.contactEmail &&
    `<a href="mailto:${SITE.contactEmail}">${SITE.contactEmail}</a>`;
  return (
    <section className="wrap">
      <div className="prose">
        <h1>About Trace</h1>
        <p className="lede">
          Trace is a public record of significant risks identified through
          evaluations of AI models, and of how each developer responds.
        </p>
        <h2>Purpose</h2>
        <p>
          An evaluation improves safety only if someone acts on it, and that
          step is difficult to follow. Developer responses are spread across
          news posts, model reports and safety pages. New models, findings and
          responses also appear so often that a one-off report is soon out of
          date.
        </p>
        <p>
          Trace monitors evaluations by
          governments, nonprofits, researchers and companies, adds
          significant-risk findings as they are published, and continues to
          check for a public response. When a developer responds, the finding's
          status and history are updated. Every entry is dated and linked to its
          source, so that anyone can verify it.
        </p>
      </div>
      <h2 id="using" className="apart">
        Using Trace
      </h2>
      <div className="use-list">
        {USES.map(([use, who, how, start]) => (
          <details key={use}>
            <summary>
              <span className="soft">{who}</span>
              <strong>{use}</strong>
            </summary>
            <div>
              <p>{how}</p>
              <p>{start}</p>
            </div>
          </details>
        ))}
      </div>
      <div className="prose">
        {/* <h2 id="team">Team</h2>
        <p>
          <Fill html={SITE.people} missing="names, roles and affiliations" />
        </p>
        <h2>Funding and independence</h2>
        <p>
          <Fill
            html={SITE.funding}
            missing="funders, and any links to AI developers or evaluators. If there are none, state this."
          />
        </p> */}
        <h2 id="corrections">Corrections and missing responses</h2>
        <p>
          Please send the record ID, a description of the error or omission, and
          a link to a public source. The record ID appears under “About this
          finding” on each finding’s page. Only public responses can be added.
        </p>
        <p>
          <Fill html={email} missing="contact email" />
        </p>
        <h2>Methodology</h2>
        <p>
          The <Link href="/methodology">methodology</Link> explains how findings
          are selected and classified, which responses qualify, and the
          limitations of the record.
        </p>
      </div>
    </section>
  );
}
