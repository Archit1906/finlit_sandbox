import { privateRequest } from "../../lib/private-request";
import type { Tick } from "./quote-chart";
export type Market = "stocks" | "crypto";
export type Quote = Tick & {
  supply?: string;
  high?: string;
  low?: string;
  drawdown?: string;
  weight?: string;
  averageCost: string | null;
  basis: string;
  realized: string;
  unrealized: string;
  pe?: string;
  pb?: string;
  cap?: string;
  eps?: string;
  yieldPct?: string;
  symbol: string;
  name: string;
  group: string;
  change: string;
  bid: string;
  ask: string;
  askSize: string;
  bidSize: string;
  spread: string;
  points: Tick[];
  free: string;
  held: string;
  value: string;
};
export type Fill = {
  order: number;
  symbol: string;
  time: string;
  side: string;
  quantity: string;
  price: string;
  total: string;
};
export type Order = {
  id: number;
  symbol: string;
  side: string;
  quantity: string;
  kind: string;
  remaining: string;
  status: string;
  reserved: string;
  price: string;
  time: string;
};
export type Preview = Order & { fee: string; total: string; fill: Fill | null };
export type Account = {
  scenario?: string;
  invested: string;
  realized: string;
  unrealized: string;
  research?: {
    index: string;
    reportsAt: string;
    news: { time: string; text: string }[];
  };
  market: Market;
  revision: number;
  version: string;
  time: string;
  end: boolean;
  cash: string;
  held: string;
  equity: string;
  change: string;
  watch: string[];
  quotes: Quote[];
  orders: Order[];
  fills: Fill[];
  notes: { id: number; symbol: string; note: string; time: string }[];
};
export type Action = { action: string; [field: string]: string | number };
export async function call<T>(market: Market, body?: Action): Promise<T> {
  const response = await privateRequest(`/api/markets/${market}`, {
    cache: "no-store",
    ...(body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ...body, key: crypto.randomUUID() }),
        }
      : {}),
  });
  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(
      data?.error?.message ??
        "Practice service unavailable. Reload to verify your account.",
    );
  }
  return response.json();
}
