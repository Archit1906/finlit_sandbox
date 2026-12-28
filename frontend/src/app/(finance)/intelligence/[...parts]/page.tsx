import { notFound, redirect } from "next/navigation";
import { Reports } from "@/features/intelligence/reports";
import "../insights.css";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ parts: string[] }>;
}) {
  const pages: Record<string, string> = {
    health: "Financial Health",
    behavior: "Behavioral Analytics",
    replay: "Decision Replay",
  };
  const path = (await params).parts.join("/");
  return {
    title: `${Object.hasOwn(pages, path) ? pages[path] : "Financial intelligence"} | FinLit Sandbox`,
  };
}
export default async function Page({
  params,
  searchParams,
}: {
  params: Promise<{ parts: string[] }>;
  searchParams: Promise<{ run?: string }>;
}) {
  const path = (await params).parts.join("/");
  if (path.split("/")[0] === "lab") redirect("/intelligence/health");
  if (!["health", "behavior", "replay"].includes(path)) notFound();
  const { run } = await searchParams;
  return (
    <Reports
      section={path}
      key={path + run}
      initial={typeof run === "string" ? run : ""}
    />
  );
}
