"use client";
import { useState } from "react";
import {
  AreaChart,
  Area,
  CartesianGrid,
  XAxis,
  YAxis,
  ResponsiveContainer,
} from "recharts";
import { Activity } from "lucide-react";

const examples = [
  {
    option: "Use savings",
    cash: "₹20,000",
    balance: 20,
    invested: "₹1,20,000",
    debt: "₹0",
    lesson: "You avoid new debt, but have less cash for the next emergency.",
  },
  {
    option: "Sell holdings",
    cash: "₹60,000",
    balance: 60,
    invested: "₹80,000",
    debt: "₹0",
    lesson: "You keep your cash reserve and have fewer investments left.",
  },
  {
    option: "Use credit",
    cash: "₹60,000",
    balance: 60,
    invested: "₹1,20,000",
    debt: "₹40,000",
    lesson:
      "You keep your cash and investments, but owe the bill plus any future interest.",
  },
];
const history = [35, 42, 38, 50, 47, 55, 60];
export function Scenario() {
  const [selected, setSelected] = useState(0);
  const scenario = examples[selected];
  const data = [...history, scenario.balance].map((cash, i) => ({
    cash,
    month: `M${i + 1}`,
  }));
  return (
    <section
      className="scenario"
      id="scenario"
      aria-label="Interactive example"
    >
      <div className="scenario-heading">
        <span>
          <Activity size={18} aria-hidden />
          Life simulator
        </span>
        <small>Illustrative example</small>
      </div>
      <div className="scenario-body">
        <h2>A ₹40,000 medical bill arrives</h2>
        <p>
          You have ₹60,000 in cash and ₹1,20,000 invested. How will you pay?
        </p>
        <fieldset>
          <legend className="sr-only">Payment method</legend>
          {examples.map(({ option }, index) => (
            <label key={option}>
              <input
                type="radio"
                name="payment"
                checked={index === selected}
                onChange={() => setSelected(index)}
              />
              {option}
            </label>
          ))}
        </fieldset>
        <div aria-live="polite" aria-atomic="true">
          <dl>
            {[
              ["Cash left", scenario.cash],
              ["Invested", scenario.invested],
              ["New debt", scenario.debt],
            ].map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          <p>Cash balance by month</p>
          <div className="cash-plot" aria-hidden="true">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart
                data={data}
                accessibilityLayer={false}
                margin={{ left: 0, right: 10, top: 6, bottom: 0 }}
              >
                <CartesianGrid
                  vertical={false}
                  stroke="var(--color-navy-700)"
                  strokeDasharray="3 4"
                />
                <XAxis
                  dataKey="month"
                  tickLine={false}
                  axisLine={false}
                  tick={{ fill: "var(--color-navy-100)", fontSize: 11 }}
                  interval={0}
                />
                <YAxis
                  width={39}
                  ticks={[0, 20, 40, 60]}
                  tickFormatter={(value) => `₹${value}k`}
                  tickLine={false}
                  axisLine={false}
                  tick={{ fill: "var(--color-navy-100)", fontSize: 11 }}
                />
                <Area
                  type="linear"
                  dataKey="cash"
                  isAnimationActive={false}
                  stroke="var(--color-navy-300)"
                  strokeWidth={2.5}
                  fill="var(--color-navy-500)"
                  fillOpacity={0.24}
                  dot={{ r: 3, fill: "var(--color-navy-900)", strokeWidth: 2 }}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <p className="scenario-lesson">{scenario.lesson}</p>
        </div>
        <details>
          <summary>Monthly cash data</summary>
          <table>
            <caption>Illustrative cash in thousands of rupees</caption>
            <tbody>
              {data.map((row) => (
                <tr key={row.month}>
                  <th scope="row">{row.month}</th>
                  <td>{row.cash}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </details>
      </div>
    </section>
  );
}
