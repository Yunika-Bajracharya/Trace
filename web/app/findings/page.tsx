import type { Metadata } from "next";
import { FindingsView } from "@/components/views/findings.tsx";

export const metadata: Metadata = { title: "Risk findings", description: "Every risk finding on record, with its developer, evaluator, date and response status." };
export default function Page() { return <FindingsView />; }
