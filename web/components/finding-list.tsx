"use client";

import { useEffect, useRef, useState } from "react";
import type { Finding } from "@/core/types.ts";
import { FindingRow } from "./parts.tsx";

/** A list shown a page at a time. Give it a key that changes with the filters, so that it starts again from the top. */
export function FindingList({ rows, size = 20 }: { rows: Finding[]; size?: number }) {
  const [shown, setShown] = useState(size), ul = useRef<HTMLUListElement>(null), left = rows.length - shown;
  useEffect(() => { if (shown > size) ul.current?.children[shown - size]?.querySelector("a")?.focus(); }, [shown, size]);
  return <><ul className="list" ref={ul}>{rows.slice(0, shown).map(f => <FindingRow key={f.id} f={f} />)}</ul>
    {left > 0 && <button type="button" className="btn show-more" onClick={() => setShown(shown + size)}>Show {Math.min(size, left)} more of {left}</button>}</>;
}
