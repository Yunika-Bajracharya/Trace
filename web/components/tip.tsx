"use client";
// The dark box that follows the pointer over charts.

import { useCallback, useLayoutEffect, useRef, useState } from "react";
import { STATUS } from "@/core/config.ts";
import { showDate } from "@/core/dates.ts";
import { when } from "@/core/format.ts";
import type { Finding } from "@/core/types.ts";

type At = { x: number; y: number; f: Finding };

function Tip({ x, y, f }: At) {
  const ref = useRef<HTMLDivElement>(null);
  useLayoutEffect(() => {
    const box = ref.current!, { width, height } = box.getBoundingClientRect();
    box.style.left = `${Math.max(8, Math.min(x + 16, innerWidth - width - 12))}px`;
    box.style.top = `${y + 20 + height > innerHeight ? y - height - 14 : y + 20}px`;
  });
  return <div className="tip" ref={ref}><b>{f.headline}</b>{f.developer}, {showDate(f.published)}. {STATUS[f.status].name} {when(f)}.</div>;
}

/** [the box to render, show it for a finding, hide it] */
export function useTip() {
  const [at, setAt] = useState<At | null>(null);
  const show = useCallback((e: { clientX: number; clientY: number }, f: Finding) => setAt({ x: e.clientX, y: e.clientY, f }), []);
  const hide = useCallback(() => setAt(null), []);
  return [at && <Tip {...at} />, show, hide] as const;
}
