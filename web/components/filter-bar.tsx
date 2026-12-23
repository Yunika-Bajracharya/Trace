"use client";

import { FILTERS, matches } from "@/core/filters.ts";
import type { Finding, Values } from "@/core/types.ts";
import { Dropdown } from "./dropdown.tsx";
import { setQuery } from "./query.tsx";

/** One filter from core/filters.ts. rows: what it narrows, before any filter is applied. */
export function FilterField({ name, rows, values, onChange, any, ...look }: { name: string; rows: Finding[]; values: Values; onChange: (values: Values) => void; any?: string; showCounts?: boolean; compact?: boolean }) {
  const { label, all, options } = FILTERS[name], others = rows.filter(f => matches(f, { ...values, [name]: "" }));
  return <Dropdown {...look} label={label} any={any ?? all} value={values[name]} onChange={v => onChange({ ...values, [name]: v })}
    options={options(rows).map(o => ({ ...o, n: others.filter(f => FILTERS[name].test(f, o.value)).length }))} />;
}

/** A row of filters with a reset button. Pass what narrow() returned. */
export function FilterBar({ rows, useful, values, showCounts }: { rows: Finding[]; useful: string[]; values: Values; showCounts?: boolean }) {
  if (!useful.length) return null;
  return <div className="pick" role="group" aria-label="Filter findings">
    {useful.map(name => <FilterField key={name} {...{ name, rows, values, showCounts }} onChange={setQuery} />)}
    {Object.keys(values).length > 0 && <button type="button" className="btn" onClick={() => setQuery({})}>Clear filters</button>}
  </div>;
}

/** The same filters without visible labels, for beside a heading. any: replaces a filter's "all" choice where the label is needed to understand it. */
export function FilterPills({ rows, useful, values, any = {} }: { rows: Finding[]; useful: string[]; values: Values; any?: Record<string, string> }) {
  if (!useful.length) return null;
  return <div className="pills" role="group" aria-label="Filter findings">
    {Object.keys(values).length > 0 && <button type="button" className="clear" onClick={() => setQuery({})}>Clear filters</button>}
    {useful.map(name => <FilterField key={name} compact showCounts={false} any={any[name]} {...{ name, rows, values }} onChange={setQuery} />)}
  </div>;
}
