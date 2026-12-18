import { Mentor } from "@/features/learning/mentor";
export const metadata = { title: "AI Mentor | FinLit Sandbox" };
export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ run?: string }>;
}) {
  const { run } = await searchParams;
  return <Mentor initial={typeof run === "string" ? run : ""} />;
}
