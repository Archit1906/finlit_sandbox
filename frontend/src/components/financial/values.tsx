import { formatINR, formatChange } from "@/lib/financial-display";
export function CurrencyValue({ amount }: { amount: string }) {
  return <span className="financial-value">{formatINR(amount)}</span>;
}
export function PercentageChange({ percent }: { percent: string }) {
  const text = formatChange(percent);
  const tone = text.startsWith("−")
    ? "tone-negative"
    : text.startsWith("+")
      ? "tone-positive"
      : "";
  return <span className={`financial-value ${tone}`}>{text}</span>;
}
