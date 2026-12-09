import type { Metadata } from "next";
// Fonts ship with the app (OFL-licensed npm packages), so builds never download them.
import "@fontsource-variable/inter";
import "@fontsource-variable/inter-tight";
import "@fontsource-variable/jetbrains-mono";
import "./globals.css";

/* ── Metadata ───────────────────────────────────────────────── */
export const metadata: Metadata = {
  title: "ONERESUME — AI-Powered Resume Generation",
  description:
    "Generate role-specific, ATS-optimized resumes from your single profile using AI.",
};

/* ── Root Layout ────────────────────────────────────────────── */
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
