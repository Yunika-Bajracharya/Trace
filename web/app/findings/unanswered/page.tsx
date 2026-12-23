import type { Metadata } from "next";
import Link from "next/link";
import { FindingList } from "@/components/finding-list.tsx";
import { PageHeading } from "@/components/parts.tsx";
import { groupBy, longWaits, significant, site } from "@/core/data.ts";
import { daysBetween, showDate } from "@/core/dates.ts";
import { plural, span } from "@/core/format.ts";

export const metadata: Metadata = { title: "No public response after one year", description: "Significant-risk findings that have gone more than a year without a public response." };

export default function Page() {
  const rows = longWaits(), developers = groupBy(rows, f => [f.developer]).map(([name, r]) => `${name} ${r.length}`).join(", ");
  return <><div className="wrap crumb"><Link href="/findings">Risk findings</Link></div>
  <section className="wrap"><PageHeading title="No public response after one year">{rows.length
    ? `${plural(rows.length, "significant-risk finding")} of ${significant.length} had no public response from the developer more than a year after publication. The longest wait is ${span(daysBetween(rows[0].published, site.as_of))}.`
    : "Every significant-risk finding older than one year has received a public response."}</PageHeading>
    <div className="prose above-list"><p>The model concerned may since have been retired or replaced. These findings remain on the record because the question to the developer still stands, and because the same problem may recur in newer models.</p>
      {rows.length > 0 && <p className="soft">By developer: {developers}. Checked up to {showDate(site.as_of)}.</p>}</div>
    <FindingList rows={rows} /></section></>;
}
