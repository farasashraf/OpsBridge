import type { Metadata } from "next";
import { Inter, JetBrains_Mono } from "next/font/google";
import "./globals.css";

const inter = Inter({
  subsets: ["latin"],
  variable: "--font-inter",
});

const jetbrainsMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
});

export const metadata: Metadata = {
  title: "OpsBridge — Multi-Tenant AI Operations & Integration Workbench",
  description:
    "Forward Deployed Engineering workbench for unstructured operational intake, RAG SOP citations, confidence-gated HITL approvals, and automated evaluations.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className={`${inter.variable} ${jetbrainsMono.variable}`}>
      <body className="font-sans antialiased bg-[#fafafa] text-zinc-950">
        {children}
      </body>
    </html>
  );
}
