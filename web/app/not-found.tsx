import Link from "next/link";
import { PageHeading } from "@/components/parts.tsx";

export default function NotFound() {
  return <section className="wrap"><PageHeading title="Page not found">The link may be outdated or incorrect.</PageHeading><Link className="btn" href="/findings">View all findings</Link></section>;
}
