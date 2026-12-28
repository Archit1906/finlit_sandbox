import Link from "next/link";
import {
  ArrowRight,
  Wallet,
  ChartCandlestick,
  HeartPulse,
  History,
  GraduationCap,
  ShieldCheck,
} from "lucide-react";
import { Scenario } from "@/features/public/scenario";

const experiences = [
  {
    title: "Financial life",
    Icon: Wallet,
    description: "Plan a month around rent, loan payments and surprises.",
    path: "simulation",
  },
  {
    title: "Stock market",
    Icon: ChartCandlestick,
    description: "Explore how a portfolio reacts to changing share prices.",
    path: "markets/stocks",
  },
  {
    title: "Financial health",
    Icon: HeartPulse,
    description: "Review your cash reserves and borrowing decisions.",
    path: "intelligence/health",
  },
  {
    title: "Decision replay",
    Icon: History,
    description: "Compare two ways to pay the same medical bill.",
    path: "intelligence/replay",
  },
  {
    title: "AI mentor",
    Icon: GraduationCap,
    description: "Review the reasoning behind your decisions.",
    path: "intelligence/mentor",
  },
];
export default function Home() {
  return (
    <>
      <section className="public-wrap hero">
        <div className="hero-copy">
          <h1>
            Learn before
            <br />
            <span>you risk.</span>
          </h1>
          <p>
            Practise managing money, investing and handling unexpected expenses
            with virtual rupees.
          </p>
          <div className="hero-actions">
            <Link href="/register" className="action">
              Start practising <ArrowRight size={18} />
            </Link>
            <Link className="action action-secondary" href="/how-it-works">
              How it works
            </Link>
          </div>
          <small>
            <ShieldCheck size={17} aria-hidden />
            No bank account or real money required
          </small>
        </div>
        <Scenario />
      </section>
      <section id="experiences" className="experience-band">
        <div className="public-wrap">
          <h2>Explore the sandbox</h2>
          <p>
            Preview the five learning experiences in the workspace directory.
          </p>
          <div className="experience-list">
            {experiences.map(({ title, Icon, description, path }) => (
              <Link key={path} href={`/workspace/${path}`}>
                <Icon size={25} aria-hidden />
                <h3>
                  {title}
                  <ArrowRight size={16} aria-hidden />
                </h3>
                <p>{description}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>
      <section className="public-wrap walkthrough">
        <div>
          <h2>What happens after the bill?</h2>
          <p>
            A single expense can change how much cash you have, what you owe and
            what stays invested. Try each option in the example to see which
            trade-off you would choose.
          </p>
          <Link href="#scenario">
            Compare the choices <ArrowRight size={16} />
          </Link>
        </div>
        <div>
          <h2>How it works</h2>
          <ol>
            <li>
              Choose a financial life or a separate market practice profile.
            </li>
            <li>Set a virtual starting point and review your choices.</li>
            <li>Explore the planned tools in your workspace.</li>
          </ol>
          <Link href="/register">
            Create a practice profile <ArrowRight size={16} />
          </Link>
        </div>
      </section>
    </>
  );
}
