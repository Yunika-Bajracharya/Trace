import { count, groupBy, site } from "@/core/data.ts";
import { day } from "@/core/dates.ts";
import type { Finding } from "@/core/types.ts";

export function Traces({ rows }: { rows: Finding[] }) {
  const lines = groupBy(rows, f => [[f.published, f.responded, f.status].join()]).map(([, same]) => same[0]).sort((a, b) => b.published.localeCompare(a.published));
  if (!lines.length) return null;
  const first = day(lines.at(-1)!.published), end = day(site.as_of); // the oldest finding touches the left edge
  const x = (date: string) => `${((day(date) - first) / (end - first) * 100).toFixed(2)}%`;
  return <svg className="traces" role="img" aria-label={`${rows.length} findings from the last 12 months drawn as lines. ${count(rows, "none")} have no public response.`}>{lines.map((f, i) => {
    // A response that was already public when the finding came out is a dot on the publication date.
    const y = `${((i + .5) / lines.length * 100).toFixed(2)}%`, from = x(f.published), to = f.responded && f.responded > f.published ? x(f.responded) : from;
    return <g key={f.id} className={`c-${f.status}`}><line x1={from} x2={f.responded ? to : "100%"} y1={y} y2={y} />{f.responded && <circle cx={to} cy={y} r="2" />}</g>;
  })}</svg>;
}
