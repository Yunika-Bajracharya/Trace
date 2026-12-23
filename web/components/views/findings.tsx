"use client";

import { useEffect, useRef, useState } from "react";
import { EVALUATOR_TYPES, STATUS } from "@/core/config.ts";
import { count, evaluatorType, findings, isSignificant, site, typesOf } from "@/core/data.ts";
import { bySource, matches } from "@/core/filters.ts";
import { plural } from "@/core/format.ts";
import { hasWords, searchText } from "@/core/search.ts";
import type { Finding, Values } from "@/core/types.ts";
import { Dropdown } from "../dropdown.tsx";
import { FilterField } from "../filter-bar.tsx";
import { FindingList } from "../finding-list.tsx";
import { PageHeading } from "../parts.tsx";
import { setQuery, withQuery } from "../query.tsx";

const FIELDS = ["status", "developer", "area", "published", "type", "evaluator", ...(findings.some(f => f.own) ? ["source"] : [])];
const NEWEST = "Newest first";
const SORTS: Record<string, { text: string; run: (rows: Finding[]) => Finding[] }> = {
  old: { text: "Oldest first", run: rows => rows.toReversed() },
  wait: { text: "Longest without a response", run: rows => rows.filter(f => f.status === "none").reverse() },
};

function downloadCsv(rows: Finding[]) {
  const cell = (s: unknown) => `"${String(s ?? "").replace(/^([=+\-@])/, "'$1").replace(/"/g, '""')}"`;
  const csv = [["id", "headline", "developer", "evaluated_by", "evaluator_type", "published", "status", "status_date", "first_response", "severity", "own_evaluation", "report_url", "record_as_of"],
    ...rows.map(f => [f.id, f.headline, f.developer, f.evaluators.join("; "), typesOf(f).map(t => EVALUATOR_TYPES[t].one).join("; "), f.published, STATUS[f.status].name, f.status_date, f.responded, f.severity, f.own ? "yes" : "no", f.report.url, site.as_of])]
    .map(r => r.map(cell).join(",")).join("\r\n");
  const a = Object.assign(document.createElement("a"), { href: URL.createObjectURL(new Blob(["\ufeff" + csv], { type: "text/csv" })), download: `trace-findings-${site.as_of}.csv` });
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

/** The search box. It keeps its own text and updates the address shortly after the typing stops. */
function SearchBox({ value, onChange }: { value: string; onChange: (q: string) => void }) {
  const [text, setText] = useState(value), sent = useRef(value), save = useRef(onChange);
  useEffect(() => { save.current = onChange; });
  useEffect(() => { if (value !== sent.current) { sent.current = value; setText(value); } }, [value]); // changed from outside, for example by "Clear filters"
  useEffect(() => {
    if (text.trim() === sent.current) return;
    const wait = setTimeout(() => { sent.current = text.trim(); save.current(sent.current); }, 180);
    return () => clearTimeout(wait);
  }, [text]);
  return <label className="field"><span className="field-label">Search</span><input type="search" value={text} onChange={e => setText(e.target.value)} placeholder="Model, developer or topic" /></label>;
}

export const FindingsView = withQuery(function Findings({ query: v }: { query: Values }) {
  const developer = v.type === "developer" || evaluatorType(v.evaluator) === "developer"; // asking for a developer's evaluations includes its own
  const source = v.source || (developer ? "all" : "");
  const pool = findings.filter(f => (v.low || isSignificant(f)) && bySource(f, source) && hasWords(searchText(f), v.q ?? ""));
  const found = pool.filter(f => matches(f, v)), rows = SORTS[v.sort]?.run(found) ?? found, quiet = count(rows, "none");
  const set = (change: Values) => setQuery({ ...v, ...change });
  const field = (name: string) => <FilterField key={name} name={name} rows={name === "source" ? findings : pool} values={v} onChange={set} showCounts={name !== "source"} />;
  return <section className="wrap"><PageHeading title="Risk findings">Select a finding to view its details, history and sources.</PageHeading>
    <div className="filters" role="group" aria-label="Filter findings"><SearchBox value={v.q ?? ""} onChange={q => set({ q })} />{FIELDS.map(field)}
      <Dropdown label="Sort by" any={NEWEST} value={v.sort} options={Object.entries(SORTS).map(([value, s]) => ({ value, text: s.text }))} onChange={sort => set({ sort })} />
      <label className="check"><input type="checkbox" checked={Boolean(v.low)} onChange={e => set({ low: e.target.checked ? "on" : "" })} /> Include low-risk findings</label></div>
    <div className="result"><p aria-live="polite"><strong>{plural(rows.length, "finding")}</strong>{quiet > 0 && !v.status && v.sort !== "wait" && `, ${quiet} with no public response`}</p>
      <div className="result-end">{Object.keys(v).length > 0 && <button type="button" className="btn" onClick={() => setQuery({})}>Clear filters</button>}
        <button type="button" className="btn" disabled={!rows.length} onClick={() => downloadCsv(rows)}>Download results (CSV)</button></div></div>
    {rows.length ? <FindingList key={JSON.stringify(v)} rows={rows} /> : <p className="empty">No findings match these filters.</p>}</section>;
});
