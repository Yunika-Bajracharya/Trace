import Link from "next/link";

/** Three findings, each a line that ends in a response, as in the charts. Curves join them on the left into an E, for evaluation. */
export const Brand = () => <Link className="brand" href="/" aria-label="Trace, home">
  <svg viewBox="0 0 18 17" width="18" height="17" aria-hidden="true"><path d="M15.5 2.5H6.5C2.8 2.5 1 3.8 1 5.5S2.8 8.5 6.5 8.5H12.5M6.5 8.5C2.8 8.5 1 9.8 1 11.5S2.8 14.5 6.5 14.5H15.5" /><circle cx="15.5" cy="2.5" r="2.2" /><circle cx="12.5" cy="8.5" r="2.2" /><circle cx="15.5" cy="14.5" r="2.2" /></svg>Trace</Link>;
