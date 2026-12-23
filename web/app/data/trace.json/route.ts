// The dataset as a download, at /data/trace.json. What the site is built from, with the finding text and quotes added.
import record from "@/data/trace.json";
import { textOf } from "@/core/texts.ts";

export const dynamic = "force-static";
export const GET = () => Response.json({ ...record, findings: record.findings.map(f => ({ ...f, ...textOf(f.id) })) });
