import type { Metadata } from "next";
import localFont from "next/font/local";
import "./globals.css";
import { cn } from "@/lib/utils";
import Link from "next/link";

const geistSans = localFont({
  src: "./fonts/GeistVF.woff",
  variable: "--font-geist-sans",
  weight: "100 900",
});
const geistMono = localFont({
  src: "./fonts/GeistMonoVF.woff",
  variable: "--font-geist-mono",
  weight: "100 900",
});

export const metadata: Metadata = {
  title: "Second Life Commerce",
  description: "AI-Powered Circular Commerce Intelligence System",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body
        className={cn(
          geistSans.variable,
          geistMono.variable,
          "font-sans antialiased bg-[#0B0F19] text-slate-100 min-h-screen flex flex-col selection:bg-emerald-500/30 selection:text-emerald-300"
        )}
      >
        {/* Navigation Bar */}
        <header className="sticky top-0 z-50 w-full border-b border-slate-800/80 bg-[#0B0F19]/85 backdrop-blur-md">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
            <div className="flex items-center gap-8">
              <Link href="/" className="flex items-center gap-2 group">
                <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-emerald-500 to-cyan-400 flex items-center justify-center font-bold text-slate-900 shadow-md group-hover:scale-105 transition-transform duration-300">
                  SL
                </div>
                <span className="font-bold text-lg bg-clip-text text-transparent bg-gradient-to-r from-emerald-400 to-cyan-300 hover:opacity-90 transition-opacity">
                  Second Life Commerce
                </span>
              </Link>
              <nav className="hidden md:flex items-center gap-6">
                <Link
                  href="/"
                  className="text-sm font-medium text-slate-300 hover:text-emerald-400 transition-colors"
                >
                  Dashboard
                </Link>
                <Link
                  href="/returns/new"
                  className="text-sm font-medium text-slate-300 hover:text-emerald-400 transition-colors"
                >
                  Submit Return
                </Link>
              </nav>
            </div>
            <div className="flex items-center gap-4">
              <span className="inline-flex items-center px-3 py-1 rounded-full text-xs font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                AI Pipeline Active
              </span>
            </div>
          </div>
        </header>

        {/* Main Workspace */}
        <main className="flex-1 w-full max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          {children}
        </main>

        {/* Footer */}
        <footer className="w-full border-t border-slate-900/60 bg-[#070A13] py-6 text-center text-slate-500 text-xs">
          <div className="max-w-7xl mx-auto px-4">
            &copy; {new Date().getFullYear()} Second Life Commerce. Circular AI Intelligence Engine.
          </div>
        </footer>
      </body>
    </html>
  );
}
