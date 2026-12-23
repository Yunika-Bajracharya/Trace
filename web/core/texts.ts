// The full finding text and the supporting quote, by finding ID.
// Kept apart from data.ts, which every page sends to the browser. Import this only from server pages.

import texts from "../data/texts.json" with { type: "json" };

export type Text = { text: string; quote: string };
export const textOf = (id: string) => (texts as Record<string, Text>)[id];
