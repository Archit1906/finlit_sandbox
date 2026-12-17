"use client";
import { useState } from "react";
import {
  Area,
  ComposedChart,
  Line,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatINR } from "@/lib/financial-display";

export type Tick = { time: string; price: string; average?: string | null };
export function QuoteChart({
  points,
  symbol,
}: {
  points: Tick[];
  symbol: string;
}) {
  const [zoom, setZoom] = useState(false);
  const [offset, pan] = useState(0);
  const [indicator, setIndicator] = useState(false);
  const safeOffset = Math.min(offset, points.length - 6);
  const visible = zoom
    ? points.slice(points.length - 6 - safeOffset, points.length - safeOffset)
    : points;
  const data = visible.map((p) => ({
    ...p,
    value: Number(p.price),
    sma: p.average ? Number(p.average) : null,
  }));
  return (
    <figure>
      <div className="desk-row">
        <figcaption>{symbol} · INR quotes</figcaption>
        <button
          type="button"
          aria-pressed={zoom}
          onClick={() => {
            setZoom(!zoom);
            pan(0);
          }}
          disabled={points.length <= 6}
        >
          Last 6 ticks
        </button>
        <button
          type="button"
          aria-pressed={indicator}
          onClick={() => setIndicator(!indicator)}
        >
          SMA 5
        </button>
      </div>
      {zoom && (
        <label>
          Earlier quotes{" "}
          <input
            type="range"
            min={0}
            max={points.length - 6}
            value={offset}
            onChange={(e) => pan(Number(e.target.value))}
          />
        </label>
      )}
      {indicator && (
        <small>
          Mean of five published prices. This smooths fluctuations and can lag a
          reversal.
        </small>
      )}
      <div aria-hidden="true" className="quote-plot">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart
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
              formatter={(_, name, p) =>
                formatINR(
                  name === "SMA 5" ? p.payload.average : p.payload.price,
                )
              }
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
            {indicator && (
              <Line
                name="SMA 5"
                dataKey="sma"
                stroke="var(--comparison)"
                strokeWidth={2}
                strokeDasharray="5 4"
                dot={false}
                isAnimationActive={false}
              />
            )}
          </ComposedChart>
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
              {indicator && <th>SMA 5</th>}
            </tr>
          </thead>
          <tbody>
            {visible.map((p) => (
              <tr key={p.time}>
                <td>{p.time}</td>
                <td>{formatINR(p.price)}</td>
                {indicator && (
                  <td>
                    {p.average ? formatINR(p.average) : "Insufficient samples"}
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
