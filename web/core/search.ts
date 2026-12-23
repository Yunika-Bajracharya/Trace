import type { Finding } from "./types.ts";

export const searchText = (f: Finding) => [f.headline, f.developer, f.models, f.report.title, f.id, ...f.evaluators, ...f.areas].join(" ").toLowerCase();
/** Every word typed appears somewhere in the text, in any order. text must be in lower case. */
export const hasWords = (text: string, q: string) => q.toLowerCase().split(/\s+/).every(w => text.includes(w));
