import { Finance } from "@/features/finance/finance";
export const metadata = { title: "Investment Portfolio | FinLit Sandbox" };
export default function Page() {
  return <Finance section="markets/portfolio" />;
}
