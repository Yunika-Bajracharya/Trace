import type { Metadata } from "next";
import { TimesView } from "@/components/views/times.tsx";

export const metadata: Metadata = { title: "Response times", description: "How long AI developers take to respond publicly to significant-risk findings." };
export default function Page() { return <TimesView />; }
