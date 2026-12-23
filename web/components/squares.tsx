"use client";

import { useRouter } from "next/navigation";
import { link } from "@/core/format.ts";
import type { Finding } from "@/core/types.ts";
import { useTip } from "./tip.tsx";

/**
 * One square per finding, coloured by the c-<status> class around it. Every finding keeps its place; those outside `on` turn grey.
 * For the pointer only: the same findings are behind the link beside it.
 */
export function Squares({ rows, on }: { rows: Finding[]; on: Finding[] }) {
  const router = useRouter(), [tip, show, hide] = useTip(), lit = new Set(on.map(f => f.id));
  return <div className="squares" aria-hidden="true" onPointerLeave={hide}>{rows.map(f => lit.has(f.id)
    ? <i key={f.id} onPointerMove={e => show(e, f)} onClick={() => router.push(link.finding(f))} />
    : <i key={f.id} className="off" onPointerMove={hide} />)}{tip}</div>;
}
