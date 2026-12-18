import { Academy } from "@/features/learning/academy";
export default async function Page({
  params,
}: {
  params: Promise<{ course: string }>;
}) {
  return <Academy course={(await params).course} />;
}
