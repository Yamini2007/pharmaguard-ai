import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = { title: "PharmaGuard AI | Risk Intelligence", description: "Real-world pharmacovigilance intelligence" };
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en" className="dark"><body>{children}</body></html>; }
