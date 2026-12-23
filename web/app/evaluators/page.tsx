import type { Metadata } from "next";
import { EvaluatorsView } from "@/components/views/organisations.tsx";

export const metadata: Metadata = { title: "Evaluators", description: "The organisations that evaluate AI models, and the responses their findings received." };
export default function Page() { return <EvaluatorsView />; }
