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
  const [section = ""] = parts;
  if (
    parts.length > 1 ||
    !["", "watchlists", "orders", "replay", "journal"].includes(section)
  )
    notFound();
  const market = (await searchParams).market === "crypto" ? "crypto" : "stocks";
  return <Desk key={market + section} market={market} section={section} />;
}
