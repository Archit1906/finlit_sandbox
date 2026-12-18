import { Academy } from "@/features/learning/academy";
const titles: Record<string, string> = {
  reserves: "Emergency reserves",
  debt: "Loans and credit cards",
  compound: "Compound interest",
  inflation: "Inflation and purchasing power",
  funds: "Mutual funds and SIPs",
  risk: "Diversification and risk",
  insurance: "Insurance and exclusions",
  safety: "Payment safety",
  fraud: "Fraud Simulator",
  quizzes: "Financial literacy quizzes",
  missions: "Missions and challenges",
  achievements: "Achievements",
  leaderboard: "Leaderboard",
};
export async function generateMetadata({
  params,
}: {
  params: Promise<{ course: string }>;
}) {
  const { course } = await params;
  return {
    title: `${Object.hasOwn(titles, course) ? titles[course] : "Lesson unavailable"} | FinLit Sandbox`,
  };
}
export default async function Page({
  params,
}: {
  params: Promise<{ course: string }>;
}) {
  return <Academy course={(await params).course} />;
}
