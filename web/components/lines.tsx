"use client";

import { useRouter } from "next/navigation";
import { type PointerEvent, useEffect, useRef, useState } from "react";
import { count, site } from "@/core/data.ts";
import { day, showDate } from "@/core/dates.ts";
import { link } from "@/core/format.ts";
import type { Finding } from "@/core/types.ts";
import { useTip } from "./tip.tsx";

const TOP = 6;

/** Year labels, or every third month when the chart covers less than about two years. */
function ticks(first: number, end: number) {
  const step = end - first < 700 ? 3 : 12, out: [string, number][] = [], y = new Date(first * 864e5).getUTCFullYear();
  for (let m = 0; ; m += step) {
    const at = Date.UTC(y, m, 1) / 864e5;
    if (at > end) return out;
    const iso = new Date(at * 864e5).toISOString().slice(0, 7);
    if (at >= first) out.push([step === 12 ? iso.slice(0, 4) : showDate(iso), at]);
  }
}

/**
 * One line per finding: starts when it was published, stops when the developer first responded.
 * from: first date on the axis. height: room to share between the lines; it grows when there are very many.
 */
export function Lines({ rows, from, height = 340 }: { rows: Finding[]; from?: string; height?: number }) {
  const box = useRef<HTMLDivElement>(null), router = useRouter(), [tip, show, hideTip] = useTip();
  const [W, setW] = useState(0), [hot, setHot] = useState(-1);
  useEffect(() => {
    const watch = new ResizeObserver(([e]) => setW(Math.round(e.contentRect.width)));
    watch.observe(box.current!);
    return () => watch.disconnect();
  }, []);

  const end = day(site.as_of), first = from ? day(from) : day(rows.at(-1)!.published) - 40;
  const step = Math.max(2, Math.min(15, height / rows.length)), H = TOP + rows.length * step + 34;
  const x = (d: number) => Math.max(0, (d - first) / (end - first) * W);
  const lines = rows.map((f, i) => ({ f, y: TOP + (i + .5) * step, a: x(day(f.published)), b: f.responded ? x(day(f.responded)) : W }));
  // Leave out labels that would touch the one after them, working back from the right edge.
  let room = W - 84;
  const labels = ticks(first, end).reverse().filter(([text, d]) => { const fits = x(d) + text.length * 7.5 < room; if (fits) room = x(d) - 8; return fits; });

  const pick = (e: { clientX: number; clientY: number; currentTarget: Element }) => {
    const r = e.currentTarget.getBoundingClientRect(), i = Math.floor((e.clientY - r.top - TOP) / step), l = lines[i], px = e.clientX - r.left;
    return l && px > Math.min(l.a, l.b) - 14 && px < Math.max(l.a, l.b) + 14 ? i : -1;
  };
  const move = (e: PointerEvent<SVGSVGElement>) => { const i = pick(e); setHot(i); i < 0 ? hideTip() : show(e, rows[i]); };
  const h = lines[hot];
  return <div className="lines" ref={box} style={{ minHeight: H }}>{W > 50 && <svg viewBox={`0 0 ${W} ${H}`} height={H} role="img" onPointerMove={move} onPointerLeave={() => { setHot(-1); hideTip(); }}
    onClick={e => { const i = pick(e); if (i >= 0) router.push(link.finding(rows[i])); }}
    aria-label={`${rows.length} findings drawn as lines from publication to developer response. ${count(rows, "none")} have no public response. The same findings are listed on the Risk findings page.`}>
    {ticks(first, end).map(([, d]) => <line key={d} className="grid" x1={x(d)} x2={x(d)} y1="0" y2={H - 26} />)}
    {lines.map(({ f, y, a, b }) => f.status === "none" ? <line key={f.id} className="w" x1={a} x2={W} y1={y} y2={y} />
      : <g key={f.id} className={`c-${f.status}`}><line className="a" x1={a} x2={b} y1={y} y2={y} /><circle cx={b} cy={y} r={Math.min(4.5, step * .72)} /></g>)}
    {h && <line className="hot" x1={Math.min(h.a, h.b - 6)} x2={h.b} y1={h.y} y2={h.y} />}
    {labels.map(([text, d]) => <text key={d} x={x(d)} y={H - 8}>{text}</text>)}
    <text x={W - 8} y={H - 8} textAnchor="end">{showDate(site.as_of.slice(0, 7))}</text></svg>}{tip}</div>;
}
