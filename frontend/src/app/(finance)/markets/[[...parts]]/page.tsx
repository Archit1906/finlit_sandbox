import { notFound } from "next/navigation";
import { Desk } from "@/features/markets/desk";
import "../markets.css";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ parts?: string[] }>;
}) {
  const [section = "", asset] = (await params).parts ?? [];
  const titles: Record<string, string> = {
    stocks: "Stock Market",
    crypto: "Crypto Market",
    watchlists: "Watchlists",
    orders: "Orders",
    journal: "Trading Journal",
    replay: "Market Replay",
    screener: "Stock screener",
    backtesting: "Strategy backtesting",
  };
  const label = Object.hasOwn(titles, section)
    ? titles[section]
    : "Practice markets";
  return {
    title: `${(asset && /^[A-Z-]{2,16}$/.test(asset) ? `${asset} · ` : "") + label} | FinLit Sandbox`,
  };
}
export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ parts?: string[] }>;
  searchParams: Promise<{ market?: string }>;
}) {
  const { parts = [] } = await params;
  const [section = "", initial = ""] = parts;
  if (section === "backtesting" && parts.length === 1)
    return (
      <section>
        <h1>Strategy backtesting</h1>
        <p>
          Deferred until historical datasets and benchmark rules are approved.
        </p>
      </section>
    );
  if (
    parts.length > 2 ||
    (initial &&
      !(section === "stocks" && /^[A-Z]{2,12}$/.test(initial)) &&
      !(section === "crypto" && /^[A-Z]{2,12}-INR$/.test(initial))) ||
    ![
      "",
      "stocks",
      "crypto",
      "screener",
      "watchlists",
      "orders",
      "replay",
      "journal",
    ].includes(section)
  )
    notFound();
  const market =
    section === "crypto" ||
    (!["stocks", "screener"].includes(section) &&
      (await searchParams).market === "crypto")
      ? "crypto"
      : "stocks";
  return (
    <Desk
      key={market + section + initial}
      initial={initial}
      market={market}
      section={section}
    />
  );
}
