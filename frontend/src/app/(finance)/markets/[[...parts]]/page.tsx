import { notFound } from "next/navigation";
import { Desk } from "@/features/markets/desk";
import "../markets.css";

export const metadata = { title: "Practice markets" };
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
