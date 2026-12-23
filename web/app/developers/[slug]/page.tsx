import type { Metadata } from "next";
import { OrganisationView } from "@/components/views/organisations.tsx";
import { findings } from "@/core/data.ts";
import { slug } from "@/core/format.ts";

type Props = { params: Promise<{ slug: string }> };
const names = [...new Set(findings.map(f => f.developer))];
const find = async ({ params }: Props) => { const { slug: s } = await params; return names.find(n => slug(n) === s)!; };

export const dynamicParams = false; // anything else is "Page not found"
export const generateStaticParams = () => names.map(n => ({ slug: slug(n) }));
export async function generateMetadata(props: Props): Promise<Metadata> { const name = await find(props); return { title: name, description: `Risk findings about AI models from ${name}, and its public response to each.` }; }
export default async function Page(props: Props) { return <OrganisationView role="developer" name={await find(props)} />; }
