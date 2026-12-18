import { Library } from "@/features/workspace/library";
export const metadata = { title: "Reports | FinLit Sandbox" };
export default async function Page({
  searchParams,
}: {
  searchParams: Promise<{ run?: string }>;
}) {
  const { run } = await searchParams;
  return (
    <Library view="Reports" initial={typeof run === "string" ? run : ""} />
  );
}
