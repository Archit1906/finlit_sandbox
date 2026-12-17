"use client";
import { useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatINR } from "@/lib/financial-display";

export type Tick = { time: string; price: string };
export function QuoteChart({
  points,
  symbol,
}: {
  points: Tick[];
  symbol: string;
}) {
  const [zoom, setZoom] = useState(false);
  const visible = zoom ? points.slice(-6) : points;
  const data = visible.map((p) => ({ ...p, value: Number(p.price) }));
  return (
    <figure>
      <div className="desk-row">
        <figcaption>{symbol} · INR quotes</figcaption>
        <button
          type="button"
          aria-pressed={zoom}
          onClick={() => setZoom(!zoom)}
          disabled={points.length <= 6}
        >
          Last 6 ticks
        </button>
      </div>
      <div aria-hidden="true" className="quote-plot">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart
            data={data}
            accessibilityLayer={false}
            margin={{ top: 12, right: 8, left: 4, bottom: 0 }}
          >
            <CartesianGrid
              vertical={false}
              stroke="var(--border)"
              strokeDasharray="3 4"
            />
            <XAxis
              dataKey="time"
              minTickGap={24}
              tick={{ fill: "var(--muted-foreground)", fontSize: 11 }}
              tickFormatter={(t: string) => t.slice(12, 17)}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              orientation="right"
              width={78}
              domain={["auto", "auto"]}
              tick={{ fill: "var(--muted-foreground)", fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              isAnimationActive={false}
              contentStyle={{
                background: "var(--surface)",
                borderColor: "var(--border)",
              }}
              formatter={(_, __, p) => formatINR(p.payload.price)}
            />
            <Area
              dataKey="value"
              name="Price"
              stroke="var(--chart-accent)"
              strokeWidth={2}
              fill="var(--chart-accent)"
              fillOpacity={0.11}
              dot={{ r: 2 }}
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
      <details>
        <summary>Quote table · synthetic data</summary>
        <table>
          <caption>{symbol} · published observations</caption>
          <thead>
            <tr>
              <th>Timestamp</th>
              <th>Price</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((p) => (
              <tr key={p.time}>
                <td>{p.time}</td>
                <td>{formatINR(p.price)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
