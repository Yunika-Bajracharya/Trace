import Link from "next/link";

/** Three findings, each a line that ends in a response, as in the charts. Cut corners join them on the left into an E, for evaluation. */
export const Brand = () => <Link className="brand" href="/" aria-label="Trace, home">
  <svg viewBox="0 0 18 17" width="18" height="17" aria-hidden="true"><path d="M15.5 2.5H3.4L1 4.9V6.1L3.4 8.5H12.5M3.4 8.5L1 10.9V12.1L3.4 14.5H15.5" /><circle cx="15.5" cy="2.5" r="2.2" /><circle cx="12.5" cy="8.5" r="2.2" /><circle cx="15.5" cy="14.5" r="2.2" /></svg>Trace</Link>;
