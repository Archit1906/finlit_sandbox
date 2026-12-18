"use client";
import Link from "next/link";
import { useState } from "react";
import {
  Area,
  Line,
  ComposedChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Field } from "@/components/ui/field";
import { Button } from "@/components/ui/button";
import { formatINR as money } from "@/lib/financial-display";

const defaults = {
  initial: "100000",
  monthly: "5000",
  target: "500000",
  months: "60",
  annual: "6",
  volatility: "12",
  expense: "0",
  when: "1",
};
const labels = {
  initial: "Starting balance (₹)",
  monthly: "Monthly contribution (₹)",
  target: "Goal (₹)",
  months: "Horizon (1–120 months)",
  annual: "Annual mean return (%)",
  volatility: "Annual volatility (%)",
  expense: "One-time expense (₹)",
  when: "Expense month",
};
type Band = {
  month: number;
  low: string;
  median: string;
  high: string;
  sample: string;
  baseline: string;
};
type Result = {
  bands: Band[];
  hits: number;
  baseHits: number;
  probability: string;
  shortfalls: number;
  version: string;
  paths: number;
  seed: number;
};
export function Laboratory({ stress }: { stress: boolean }) {
  const [form, set] = useState({
    ...defaults,
    expense: stress ? "40000" : "0",
  });
  const [error, fail] = useState("");
  const [result, render] = useState<Result>();
  const [sample, show] = useState(false);
  const [busy, lock] = useState(false);
  const last = result?.bands.at(-1);
  return (
    <div className="insights">
      <header>
        <small>Nominal INR · Educational model</small>
        <h1>Future Laboratory</h1>
      </header>
      <nav className="insight-tabs" aria-label="Lab experiments">
        <Link
          href="/intelligence/lab/monte-carlo"
          aria-current={!stress ? "page" : undefined}
        >
          Monte Carlo
        </Link>
        <Link
          href="/intelligence/lab/stress-test"
          aria-current={stress ? "page" : undefined}
        >
          Stress test
        </Link>
        <Link href="/intelligence/health">Financial Health</Link>
      </nav>
      <div className="insight-grid lab">
        <form
          className="panel"
          onSubmit={async (e) => {
            e.preventDefault();
            if (busy) return;
            fail("");
            lock(true);
            try {
              const response = await fetch("/api/lab", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                  ...form,
                  months: Number(form.months),
                  when: Number(form.when),
                }),
              });
              if (!response.ok)
                throw new Error(
                  response.status === 422
                    ? "Check the goal, month range and percentage limits."
                    : "Could not run this projection. Retry.",
                );
              render(await response.json());
            } catch (e) {
              fail(e instanceof Error ? e.message : "Projection failed.");
            } finally {
              lock(false);
            }
          }}
        >
          <h2>Scenario inputs</h2>
          <fieldset disabled={busy}>
            {(Object.keys(labels) as (keyof typeof labels)[]).map((k) => (
              <Field
                key={k}
                label={labels[k]}
                required
                type="number"
                step={["when", "months"].includes(k) ? 1 : "0.01"}
                min={
                  k === "annual"
                    ? -100
                    : k === "target"
                      ? 0.01
                      : ["months", "when"].includes(k)
                        ? 1
                        : 0
                }
                max={
                  k === "when"
                    ? Number(form.months)
                    : k === "months"
                      ? 120
                      : ["annual", "volatility"].includes(k)
                        ? 100
                        : 999999999999.99
                }
                value={form[k]}
                onChange={(e) => {
                  set({ ...form, [k]: e.target.value });
                  render(undefined);
                  fail("");
                }}
              />
            ))}
            <Button type="submit">
              {busy ? "Calculating…" : "Run 1,000 paths"}
            </Button>
          </fieldset>
          {error && <p role="alert">{error}</p>}
        </form>
        <section className="panel">
          <h2>Projected balances</h2>
          {result && last ? (
            <>
              <div role="status">
                <div className="big-score">{result.probability}%</div>
                {result.hits} of 1,000 paths reached {money(form.target)} at
                month {form.months}.
              </div>
              <p>
                Median {money(last.median)} · Middle 80% from {money(last.low)}{" "}
                to {money(last.high)}.
              </p>
              <div className="fan" aria-hidden="true">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart
                    accessibilityLayer={false}
                    data={result.bands.map((b) => ({
                      ...b,
                      range: [Number(b.low), Number(b.high)],
                      mid: Number(b.median),
                      base: Number(b.baseline),
                      path: Number(b.sample),
                    }))}
                    margin={{ top: 10, right: 10, left: 0, bottom: 4 }}
                  >
                    <CartesianGrid vertical={false} stroke="var(--border)" />
                    <XAxis
                      dataKey="month"
                      tick={{ fontSize: 11, fill: "var(--muted-foreground)" }}
                    />
                    <YAxis
                      width={64}
                      tickFormatter={(v) =>
                        new Intl.NumberFormat("en-IN", {
                          notation: "compact",
                        }).format(v)
                      }
                      tick={{ fontSize: 11, fill: "var(--muted-foreground)" }}
                    />
                    <Tooltip
                      isAnimationActive={false}
                      content={({ payload }) => {
                        const point = payload?.[0]?.payload as Band | undefined;
                        return point ? (
                          <div className="panel">
                            Month {point.month}
                            <br />
                            P10 {money(point.low)}
                            <br />
                            P50 {money(point.median)}
                            <br />
                            P90 {money(point.high)}
                          </div>
                        ) : null;
                      }}
                    />
                    <Area
                      dataKey="range"
                      stroke="none"
                      fill="var(--chart-accent)"
                      fillOpacity={0.24}
                      isAnimationActive={false}
                    />
                    <Line
                      dataKey="mid"
                      dot={false}
                      stroke="var(--chart-accent)"
                      strokeWidth={3}
                      isAnimationActive={false}
                    />
                    {Number(form.expense) > 0 && (
                      <Line
                        dataKey="base"
                        stroke="var(--comparison)"
                        strokeDasharray="6 4"
                        dot={false}
                        isAnimationActive={false}
                      />
                    )}
                    {sample && (
                      <Line
                        dataKey="path"
                        stroke="var(--foreground)"
                        strokeDasharray="2 3"
                        dot={false}
                        isAnimationActive={false}
                      />
                    )}
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
              <small>
                Months · INR · Solid median with a shaded 10th–90th percentile
                range.{" "}
                {Number(form.expense) > 0 &&
                  "Dashed line shows the median without the expense."}
              </small>
              <label className="sample">
                <input
                  type="checkbox"
                  checked={sample}
                  onChange={(e) => show(e.target.checked)}
                />{" "}
                Show one path as a dotted line
              </label>
              <details>
                <summary>Monthly values</summary>
                <section
                  className="bands"
                  aria-label="Monthly balances"
                  // biome-ignore lint/a11y/noNoninteractiveTabindex: Keyboard users need to scroll the table.
                  tabIndex={0}
                >
                  <table>
                    <caption>Nominal balance by month</caption>
                    <thead>
                      <tr>
                        {[
                          "Month",
                          "P10",
                          "Median",
                          "P90",
                          "No expense",
                          ...(sample ? ["Path 1"] : []),
                        ].map((h) => (
                          <th key={h}>{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody>
                      {result.bands.map((b) => (
                        <tr key={b.month}>
                          <th>{b.month}</th>
                          <td>{money(b.low)}</td>
                          <td>{money(b.median)}</td>
                          <td>{money(b.high)}</td>
                          <td>{money(b.baseline)}</td>
                          {sample && <td>{money(b.sample)}</td>}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </section>
              </details>
            </>
          ) : (
            <p>
              {busy
                ? "Running the same monthly draws with and without the expense…"
                : "Set a goal and run the experiment to see the range of outcomes. The starting values are fictional examples."}
            </p>
          )}
        </section>
        <aside className="panel">
          <h2>Reading the results</h2>
          {result && last && (
            <>
              <h3>Without the expense</h3>
              <p>
                {result.baseHits} paths met the goal. Median balance{" "}
                {money(last.baseline)}.
              </p>
              <p>
                {result.shortfalls} paths could not cover the full expense.
                Balances stop at zero and unpaid costs are excluded.
              </p>
              <small>
                {result.version} · PCG64 seed {result.seed}
              </small>
            </>
          )}
          <p>
            The percentage describes simulated outcomes under your assumptions.
            Actual returns can fall outside this range.
          </p>
          <h3>Model assumptions</h3>
          <p>
            Independent normal monthly returns use the annual mean divided by 12
            and annual volatility divided by √12. A loss is capped at 100%.
          </p>
          <p>
            Each month applies returns, then contributions, then any expense.
            Identical inputs reuse the same draws. The model excludes inflation,
            fees and taxes.
          </p>
          <p>Retirement and portfolio optimization are deferred.</p>
        </aside>
      </div>
    </div>
  );
}
