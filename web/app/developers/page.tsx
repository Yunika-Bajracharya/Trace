import type { Metadata } from "next";
import { DevelopersView } from "@/components/views/organisations.tsx";

export const metadata: Metadata = { title: "Developers", description: "How each AI developer has responded to significant-risk findings about its models." };
export default function Page() { return <DevelopersView />; }
