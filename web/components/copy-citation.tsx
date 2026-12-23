"use client";

import { useState } from "react";

/** text is the citation without the page's address, which is added when copying. */
export function CopyCitation({ text }: { text: string }) {
  const [label, setLabel] = useState("Copy citation");
  const copy = async () => {
    try { await navigator.clipboard.writeText(`${text} ${location.href}`); setLabel("Copied"); } catch { setLabel("Copy failed"); }
    setTimeout(() => setLabel("Copy citation"), 1800);
  };
  return <button type="button" className="btn" onClick={copy}>{label}</button>;
}
