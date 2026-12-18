import { notFound } from "next/navigation";
import { Life } from "@/features/life/life";
import "../life.css";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ parts?: string[] }>;
}) {
  const [id, view] = (await params).parts ?? [];
  const label = !id
    ? "Life Simulator"
    : id === "new"
      ? "New simulation"
      : view === "timeline"
        ? "Simulation timeline"
        : view === "summary"
          ? "Simulation summary"
          : "Simulation workspace";
  return { title: `${label} | FinLit Sandbox` };
}
export default async function Page({
  params,
}: {
  params: Promise<{ parts?: string[] }>;
}) {
  const { parts = [] } = await params;
  const [id, view] = parts;
  if (
    parts.length > 2 ||
    (view && (!["timeline", "summary"].includes(view) || id === "new")) ||
    (id &&
      id !== "new" &&
      !/^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/.test(id))
  )
    notFound();
  return <Life key={parts.join("/")} id={id} view={view} />;
}
