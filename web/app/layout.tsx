import type { Metadata, Viewport } from "next";
import { Archivo } from "next/font/google";
import type { ReactNode } from "react";
import { Footer } from "@/components/footer.tsx";
import { Header } from "@/components/header.tsx";
import { SITE } from "@/core/config.ts";
import "./globals.css";

const archivo = Archivo({ subsets: ["latin"], axes: ["wdth"], variable: "--font" });

export const metadata: Metadata = { title: { default: SITE.tagline, template: `%s | ${SITE.name}` }, description: SITE.description };
export const viewport: Viewport = { themeColor: "#e9f1f6" };

export default function Layout({ children }: { children: ReactNode }) {
  return <html lang="en" className={archivo.variable} data-scroll-behavior="smooth"><body>
    <a className="skip" href="#main">Skip to content</a>
    {SITE.notice && <p className="notice">{SITE.notice}</p>}
    <Header />
    <main id="main" tabIndex={-1}>{children}</main>
    <Footer />
  </body></html>;
}
