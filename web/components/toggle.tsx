"use client";

import { type ReactNode, useEffect, useRef } from "react";

/** A section that is closed at first. With an id, it opens when a link such as /methodology#terms leads to it. */
export function Toggle({ title, id, children }: { title: string; id?: string; children: ReactNode }) {
  const box = useRef<HTMLDetailsElement>(null);
  useEffect(() => {
    if (!id) return;
    const open = () => { box.current!.open = true; }, check = () => { if (window.location.hash === `#${id}`) open(); };
    const click = (e: MouseEvent) => { if ((e.target as Element).closest?.(`a[href$="#${id}"]`)) open(); }; // a link on the same page
    check();
    window.addEventListener("hashchange", check);
    document.addEventListener("click", click);
    return () => { window.removeEventListener("hashchange", check); document.removeEventListener("click", click); };
  }, [id]);
  return <details className="more" ref={box} id={id}><summary>{title}</summary>{children}</details>;
}
