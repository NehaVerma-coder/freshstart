import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "FreshStart — Offer Inbox Agent",
  description: "Unattended inbox agent for Indian freshers: quarantines fake offers, rescues real ones.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">{children}</body>
    </html>
  );
}
