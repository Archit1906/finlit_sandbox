import Link from "next/link";
import { ChartNoAxesCombined } from "lucide-react";
import { Appearance } from "@/features/public/appearance";
import "./public.css";

export const metadata = {
  title: {
    default: "FinLit Sandbox | Learn before you risk",
    template: "%s | FinLit Sandbox",
  },
};
export default function PublicLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <div className="public-site">
      <a href="#public-main" className="public-skip">
        Skip to content
      </a>
      <header className="public-header">
        <div className="public-wrap">
          <Link href="/" className="wordmark">
            <ChartNoAxesCombined size={29} aria-hidden />
            FinLit Sandbox
          </Link>
          <nav aria-label="Main">
            <Link href="/#experiences">Experiences</Link>
            <Link href="/how-it-works">How it works</Link>
            <Link href="/about">About</Link>
          </nav>
          <div className="entry-links">
            <Appearance />
            <Link href="/login">Profiles</Link>
            <Link href="/register" className="action">
              Get started
            </Link>
          </div>
        </div>
      </header>
      <main id="public-main" tabIndex={-1}>
        {children}
      </main>
      <footer>
        <div className="public-wrap">
          <div>
            <strong>FinLit Sandbox</strong>
            <p>For education only. All money and trades are virtual.</p>
          </div>
          <nav aria-label="Resources">
            <Link href="/about#privacy">Privacy</Link>
            <Link href="/about#terms">Terms of use</Link>
            <Link href="/how-it-works#resources">Resources</Link>
            <Link href="/workspace">Workspace preview</Link>
          </nav>
        </div>
      </footer>
    </div>
  );
}
