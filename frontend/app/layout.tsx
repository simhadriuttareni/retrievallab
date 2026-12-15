import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "RetrievalLab — RAG with Evaluations",
  description: "Hybrid retrieval, reranking, grounded citations, and a 200-question evaluation suite.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <header className="topbar">
          <div className="topbar-inner">
            <Link href="/" className="brand">
              <span className="brand-mark">RL</span>
              <span>RetrievalLab</span>
            </Link>
            <nav className="nav-links">
              <Link href="/" className="nav-link">Ask</Link>
              <Link href="/evaluation" className="nav-link">Evaluation</Link>
            </nav>
          </div>
        </header>
        <main>{children}</main>
      </body>
    </html>
  );
}