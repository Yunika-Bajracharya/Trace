import Link from "next/link";
import { SITE } from "@/core/config.ts";
import { site } from "@/core/data.ts";
import { showDate } from "@/core/dates.ts";
import { Brand } from "./brand.tsx";

const LINKS: Record<string, [href: string, text: string][]> = {
  Explore: [
    ["/findings", "Risk findings"],
    ["/developers", "Developers"],
    ["/evaluators", "Evaluators"],
    ["/response-times", "Response times"],
    ["/findings/unanswered", "No response after one year"],
  ],
  "Understand the record": [
    ["/methodology#reading", "How to read a finding"],
    ["/methodology#terms", "Key terms"],
    ["/methodology", "Methodology"],
    ["/methodology#limitations", "Limitations"],
  ],
  About: [
    ["/about", "About Trace"],
    ["/about#using", "Using Trace"],
    // ["/about#team", "Team and funding"],
    ["/about#corrections", "Corrections"],
  ],
};

export function Footer() {
  return (
    <footer>
      <div className="wrap foot">
        <div className="foot-about">
          <Brand />
          <p>{SITE.description}</p>
        </div>
        {Object.entries(LINKS).map(([title, links]) => (
          <nav key={title} aria-label={title}>
            <h2>{title}</h2>
            <ul>
              {links.map(([href, text]) => (
                <li key={href}>
                  <Link href={href}>{text}</Link>
                </li>
              ))}
              {title === "About" && (
                <li>
                  <a href="/data/trace.json" download>
                    Download the dataset
                  </a>
                </li>
              )}
              {title === "About" && SITE.contactEmail && (
                <li>
                  <a href={`mailto:${SITE.contactEmail}`}>Report an error</a>
                </li>
              )}
            </ul>
          </nav>
        ))}
      </div>
      <div className="wrap foot-note">
        <p>
          “No public response found” does not mean that a developer took no
          action. It may have acted privately.
        </p>
        <p>Record last updated {showDate(site.as_of)}.</p>
      </div>
    </footer>
  );
}
