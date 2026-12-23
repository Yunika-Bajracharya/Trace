import type { Metadata } from "next";
import { OrganisationView } from "@/components/views/organisations.tsx";
import { site } from "@/core/data.ts";
import { slug } from "@/core/format.ts";

type Props = { params: Promise<{ slug: string }> };
const names = Object.keys(site.evaluators);
const find = async ({ params }: Props) => { const { slug: s } = await params; return names.find(n => slug(n) === s)!; };

export const dynamicParams = false; // anything else is "Page not found"
export const generateStaticParams = () => names.map(n => ({ slug: slug(n) }));
export async function generateMetadata(props: Props): Promise<Metadata> { const name = await find(props); return { title: name, description: `Risk findings published by ${name}, and how AI developers responded.` }; }
export default async function Page(props: Props) { return <OrganisationView role="evaluator" name={await find(props)} />; }
