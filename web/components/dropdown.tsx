"use client";
// The dropdown used for every filter. Radix handles the keyboard, typing to jump, and screen readers.

import { Select } from "radix-ui";
import { useId, useRef, useState } from "react";
import type { Status } from "@/core/types.ts";
import type { Option } from "@/core/filters.ts";
import { STATUS } from "@/core/config.ts";
import { Glyph } from "./parts.tsx";

const ANY = "any"; // Radix keeps "" for itself
const ROOM = 200; // with this many pixels free below, the menu opens downwards and scrolls, so it never covers the heading

const Check = () => <svg viewBox="0 0 16 16" width="15" height="15" aria-hidden="true"><path d="m3 8.5 3.2 3.2L13 4.8" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" /></svg>;

const Arrow = () => <svg className="select-arrow" viewBox="0 0 12 8" width="12" height="8" aria-hidden="true"><path d="m1.5 1.5 4.5 4.5 4.5-4.5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" /></svg>;

function Item({ value, text, n }: { value: string; text: string; n?: number }) {
  return <Select.Item className="menu-item" value={value || ANY} disabled={n === 0} textValue={text}>
    <Select.ItemIndicator className="menu-check"><Check /></Select.ItemIndicator>
    {Object.hasOwn(STATUS, value) && <Glyph status={value as Status} />}
    <Select.ItemText>{text}</Select.ItemText>{n !== undefined && <span className="menu-n">{n}</span>}
  </Select.Item>;
}

/** compact: smaller, with the label for screen readers only. any: the choice that switches the filter off. n on an option: how many findings it would show; 0 greys it out. */
export function Dropdown({ label, any, options, value = "", onChange, showCounts = true, compact }:
  { label: string; any: string; options: (Option & { n?: number })[]; value?: string; onChange: (value: string) => void; showCounts?: boolean; compact?: boolean }) {
  const id = useId(), button = useRef<HTMLButtonElement>(null), [down, setDown] = useState(true), chosen = options.find(o => o.value === value);
  const groups = [...new Set(options.map(o => o.group))];
  const item = (o: Option & { n?: number }) => <Item key={o.value} value={o.value} text={o.text} n={showCounts || o.n === 0 ? o.n : undefined} />;
  return <div className="field"><span id={`${id}l`} className={compact ? "sr" : "field-label"}>{label}</span>
    <Select.Root value={chosen ? value : ANY} onValueChange={v => onChange(v === ANY ? "" : v)}
      onOpenChange={open => { if (open) setDown(innerHeight - button.current!.getBoundingClientRect().bottom > ROOM); }}>
      <Select.Trigger ref={button} className={compact ? "select compact" : "select"} aria-labelledby={`${id}l ${id}v`} data-on={chosen ? "" : undefined}>
        <span id={`${id}v`} className="select-text"><Select.Value>{chosen?.text ?? any}</Select.Value></span>
        <Select.Icon asChild><Arrow /></Select.Icon>
      </Select.Trigger>
      <Select.Portal><Select.Content className="menu" position="popper" avoidCollisions={!down} sideOffset={6} collisionPadding={12}>
        <Select.ScrollUpButton className="menu-more"><Arrow /></Select.ScrollUpButton>
        <Select.Viewport>
          <Item value="" text={any} />
          <Select.Separator className="menu-rule" />
          {groups.map(g => g ? <Select.Group key={g}><Select.Label className="menu-label">{g}</Select.Label>{options.filter(o => o.group === g).map(item)}</Select.Group> : options.filter(o => !o.group).map(item))}
        </Select.Viewport>
        <Select.ScrollDownButton className="menu-more"><Arrow /></Select.ScrollDownButton>
      </Select.Content></Select.Portal>
    </Select.Root></div>;
}
