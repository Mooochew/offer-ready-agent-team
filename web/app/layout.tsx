import type { Metadata } from "next";

import FlowSteps from "@/components/FlowSteps";
import Header from "@/components/Header";

import "./globals.css";

export const metadata: Metadata = {
  title: "Offer Ready",
  description: "A six-agent career agency on your machine",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <Header />
        <main className="main">
          <FlowSteps />
          {children}
        </main>
      </body>
    </html>
  );
}
