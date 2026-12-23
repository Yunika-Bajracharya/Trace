// Dates as text, and counts of days between them.

const MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
/** Days since 1970. Takes YYYY, YYYY-MM or YYYY-MM-DD. */
export const day = (s: string) => { const [y, m = 1, d = 1] = s.split("-").map(Number); return Date.UTC(y, m - 1, d) / 864e5; };
export const addDays = (s: string, n: number) => new Date((day(s) + n) * 864e5).toISOString().slice(0, 10);
export const daysBetween = (a: string, b: string) => day(b) - day(a);
export const showDate = (s: string) => { const [y, m, d] = s.split("-"); return [d && +d, m && MONTHS[+m - 1], y].filter(Boolean).join(" "); };

/** "Jan to May 2026", or "Mar 2023 to Jun 2024" when the years differ. */
export const showPeriod = (from: string, to: string) => from === to ? showDate(to) : `${from.slice(0, 4) === to.slice(0, 4) ? showDate(from).split(" ")[0] : showDate(from)} to ${showDate(to)}`;
