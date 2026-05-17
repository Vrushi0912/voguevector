import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Navbar from "@/components/layout/Navbar";

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: "VogueVector | AI Fashion Intelligence",
  description: "Stop choice paralysis. Aggregated, normalized fashion comparisons instantly.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body
        className={`${inter.variable} antialiased selection:bg-purple-600 selection:text-white bg-gray-950 text-gray-200 min-h-screen flex flex-col font-sans`}
      >
        <Navbar />
        <main className="flex-1 mt-16">
            {children}
        </main>
      </body>
    </html>
  );
}
