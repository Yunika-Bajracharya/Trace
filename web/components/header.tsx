"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Brand } from "./brand.tsx";
import { Search } from "./search.tsx";

export const NAV = [["/findings", "Risk findings"], ["/developers", "Developers"], ["/evaluators", "Evaluators"], ["/methodology", "Methodology"], ["/about", "About"]];
const PARENT: Record<string, string> = { "/response-times": "/developers" }; // pages that belong under another item

export function Header() {
  const path = usePathname(), [open, setOpen] = useState(false);
  const section = NAV.find(([href]) => (PARENT[path] ?? path).startsWith(href))?.[0];
  useEffect(() => setOpen(false), [path]);
  useEffect(() => {
    const close = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    addEventListener("keydown", close);
    return () => removeEventListener("keydown", close);
  }, []);
  return <header className="top"><Brand />
    <nav id="menu" aria-label="Main" className={open ? "open" : undefined}>{NAV.map(([href, text]) =>
      <Link key={href} href={href} onClick={() => setOpen(false)} aria-current={section === href ? path === href ? "page" : "true" : undefined}><span>{text}</span></Link>)}</nav>
    <div className="top-end"><Search />
      <button type="button" className="burger" aria-label="Menu" aria-expanded={open} aria-controls="menu" onClick={() => setOpen(!open)}><i /><i /></button></div>
  </header>;
}
