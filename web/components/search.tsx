"use client";
// Site search. Opens from the header, with "/" or Ctrl+K (Cmd+K on a Mac).

import { Command } from "cmdk";
import { useRouter } from "next/navigation";
import { Dialog } from "radix-ui";
import { useEffect, useState } from "react";
import { STATUS } from "@/core/config.ts";
import { findings, groupBy } from "@/core/data.ts";
import { link } from "@/core/format.ts";
import { hasWords, searchText } from "@/core/search.ts";
import { evaluatorNote, Glyph } from "./parts.tsx";

const PAGES = [["/findings", "All risk findings"], ["/response-times", "Response times"], ["/findings/unanswered", "No public response after one year"], ["/methodology#reading", "How to read a finding"], ["/methodology", "Methodology"], ["/about", "About Trace"]];
const SHOWN = 6;

const Icon = () => <svg viewBox="0 0 16 16" width="17" height="17" aria-hidden="true"><path d="m11 11 3.6 3.6M12 7A5 5 0 1 1 2 7a5 5 0 0 1 10 0Z" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" /></svg>;

function Results({ q, go }: { q: string; go: (href: string) => void }) {
  const found = q ? findings.filter(f => hasWords(searchText(f), q)) : [];
  const developers = groupBy(findings, f => [f.developer]).filter(([name]) => hasWords(name.toLowerCase(), q));
  const evaluators = q ? groupBy(findings, f => f.evaluators).filter(([name]) => hasWords(name.toLowerCase(), q)) : [];
  const pages = PAGES.filter(([, text]) => hasWords(text.toLowerCase(), q));
  const row = (href: string, text: string, note = "") => <Command.Item key={href} value={href} onSelect={go}><span>{text}</span><small>{note}</small></Command.Item>;
  const all = link.findings({ q, low: "on", ...(findings.some(f => f.own) && { source: "all" }) });
  return <Command.List className="search-list">
    <Command.Empty className="search-empty">Nothing on record matches “{q}”.</Command.Empty>
    {developers.length > 0 && <Command.Group heading="Developers">{developers.slice(0, SHOWN).map(([name, rows]) => row(link.developer(name), name, `${rows.length} on record`))}</Command.Group>}
    {evaluators.length > 0 && <Command.Group heading="Evaluators">{evaluators.slice(0, 4).map(([name]) => row(link.evaluator(name), name, evaluatorNote(name)))}</Command.Group>}
    {found.length > 0 && <Command.Group heading="Risk findings">
      {found.slice(0, SHOWN).map(f => <Command.Item key={f.id} value={link.finding(f)} onSelect={go}><Glyph status={f.status} /><span>{f.headline}</span><small>{f.developer}<span className="sr">, {STATUS[f.status].name}</span></small></Command.Item>)}
      {found.length > SHOWN && row(all, `View all ${found.length} matching findings`)}</Command.Group>}
    {pages.length > 0 && <Command.Group heading="Pages">{pages.map(([href, text]) => row(href, text))}</Command.Group>}
  </Command.List>;
}

export function Search() {
  const router = useRouter(), [open, setOpen] = useState(false), [q, setQ] = useState("");
  useEffect(() => {
    const key = (e: KeyboardEvent) => {
      const typing = (e.target as Element).closest?.("input, textarea, select, [contenteditable], [role=listbox]");
      if ((e.key === "/" && !typing && !e.ctrlKey && !e.metaKey && !e.altKey) || (e.key.toLowerCase() === "k" && (e.ctrlKey || e.metaKey))) { e.preventDefault(); setOpen(true); }
    };
    addEventListener("keydown", key);
    return () => removeEventListener("keydown", key);
  }, []);
  const go = (href: string) => { setOpen(false); router.push(href); };
  return <Dialog.Root open={open} onOpenChange={next => { setOpen(next); if (next) setQ(""); }}>
    <Dialog.Trigger className="search-button"><Icon /><span>Search</span><kbd aria-hidden="true">/</kbd></Dialog.Trigger>
    <Dialog.Portal><Dialog.Overlay className="search-shade" />
      <Dialog.Content className="search" aria-describedby={undefined}><Dialog.Title className="sr">Search Trace</Dialog.Title>
        <Command shouldFilter={false} label="Search Trace">
          <div className="search-top"><Icon /><Command.Input value={q} onValueChange={setQ} placeholder="Search the record" /><Dialog.Close className="search-close">Close</Dialog.Close></div>
          <Results q={q.trim()} go={go} />
        </Command></Dialog.Content></Dialog.Portal></Dialog.Root>;
}
