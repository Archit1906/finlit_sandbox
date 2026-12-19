import Link from "next/link";
import { useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
  Pie,
  PieChart,
  Cell,
} from "recharts";
import {
  ArrowUpRight,
  Wallet,
  Landmark,
  ChartPie,
  Scale,
  CalendarDays,
} from "lucide-react";
import { CurrencyValue as Money } from "@/components/financial/values";
import { DataTable } from "@/components/ui/data-table";
import type { Context, Summary } from "./plan";
import type { Overview } from "./wallet";

const history = [
  { month: "Jan", worth: 235400, income: 74000, expenses: 45100 },
  { month: "Feb", worth: 263300, income: 74000, expenses: 46100 },
  { month: "Mar", worth: 275500, income: 74000, expenses: 61800 },
  { month: "Apr", worth: 315050, income: 80000, expenses: 40450 },
  { month: "May", worth: 336050, income: 80000, expenses: 59000 },
  { month: "Jun", worth: 374850, income: 80000, expenses: 41200 },
];
const transactions = [
  {
    date: "28 Jun",
    label: "Index fund purchase",
    kind: "Transfer",
    amount: "-15000",
  },
  { date: "21 Jun", label: "Groceries", kind: "Expense", amount: "-3200" },
  { date: "12 Jun", label: "Health premium", kind: "Expense", amount: "-1200" },
  { date: "05 Jun", label: "Rent", kind: "Expense", amount: "-22000" },
  { date: "01 Jun", label: "Salary", kind: "Income", amount: "80000" },
];
const axis = { fontSize: 11, fill: "var(--muted-foreground)" };
const tooltip = {
  background: "var(--surface)",
  border: "1px solid var(--border)",
  color: "var(--foreground)",
  fontSize: 13,
};
const formatTick = (value: number) => `₹${value / 1000}k`;
function Plot({ flow = false }: { flow?: boolean }) {
  const [months, setMonths] = useState(6);
  const rows = history.slice(-months);
  const axes = (
    <>
      <CartesianGrid
        stroke="var(--border)"
        vertical={false}
        strokeDasharray="4 4"
      />
      <XAxis dataKey="month" tick={axis} axisLine={false} tickLine={false} />
      <YAxis
        width={52}
        tick={axis}
        tickFormatter={formatTick}
        axisLine={false}
        tickLine={false}
      />
      <Tooltip
        contentStyle={tooltip}
        formatter={(value) => <Money amount={String(value)} />}
      />
    </>
  );
  return (
    <>
      <div className="panel-title">
        <h2>{flow ? "Cash flow" : "Net worth over time"}</h2>
        {flow ? (
          <span className="flow-key">
            <i />
            Income
            <i />
            Expenses
          </span>
        ) : (
          <select
            className="control"
            aria-label="Net worth range"
            value={months}
            onChange={(e) => setMonths(Number(e.target.value))}
          >
            <option value={6}>6 months</option>
            <option value={3}>3 months</option>
          </select>
        )}
      </div>
      <div className="finance-chart" aria-hidden="true">
        <ResponsiveContainer width="100%" height="100%">
          {flow ? (
            <BarChart data={rows} accessibilityLayer={false}>
              {axes}
              <Bar
                name="Income"
                dataKey="income"
                fill="var(--chart-accent)"
                isAnimationActive={false}
              />
              <Bar
                name="Expenses"
                dataKey="expenses"
                fill="var(--comparison)"
                isAnimationActive={false}
              />
            </BarChart>
          ) : (
            <AreaChart
              data={rows}
              accessibilityLayer={false}
              margin={{ right: 18, top: 10 }}
            >
              {axes}
              <Area
                dataKey="worth"
                name="Net worth"
                stroke="var(--chart-accent)"
                strokeWidth={3}
                fill="var(--chart-accent)"
                fillOpacity={0.1}
                dot={{ r: 3 }}
                isAnimationActive={false}
              />
            </AreaChart>
          )}
        </ResponsiveContainer>
      </div>
      <details>
        <summary>View monthly values</summary>
        <DataTable
          compact
          caption={flow ? "Illustrative cash flow" : "Illustrative net worth"}
          rows={rows}
          rowKey={(r) => r.month}
          columns={[
            { key: "month", heading: "Month", render: (r) => r.month },
            ...(flow
              ? (["income", "expenses"] as const)
              : (["worth"] as const)
            ).map((key) => ({
              key,
              heading:
                key === "worth"
                  ? "Net worth"
                  : key === "income"
                    ? "Income"
                    : "Expenses",
              numeric: true,
              render: (r: (typeof history)[number]) => (
                <Money amount={String(r[key])} />
              ),
            })),
          ]}
        />
      </details>
    </>
  );
}
export function PanelLink({
  href,
  children,
}: {
  href: string;
  children: string;
}) {
  return (
    <Link className="panel-link" href={href}>
      {children}
      <ArrowUpRight size={15} aria-hidden />
    </Link>
  );
}
export function GoalList({
  context,
  summary,
}: {
  context: Context;
  summary: Summary;
}) {
  return (
    <ul className="finance-goals">
      {!context.plan.goals.length && (
        <li>No goals set. Add a goal to track progress.</li>
      )}
      {context.plan.goals.map((goal, i) => {
        const progress = summary.progress[i];
        return (
          <li key={goal.name}>
            <div className="panel-title">
              <strong>{goal.name}</strong>
              <span>{progress === null ? "Set a target" : `${progress}%`}</span>
            </div>
            {progress !== null && (
              <>
                <progress
                  aria-label={goal.name}
                  max={100}
                  value={Number(progress)}
                />
                <small>
                  <Money amount={goal.saved} /> of{" "}
                  <Money amount={goal.target} />
                  {goal.deadline && ` · Due ${goal.deadline}`}
                </small>
              </>
            )}
          </li>
        );
      })}
    </ul>
  );
}
export function EventList({ example }: { example: boolean }) {
  return example ? (
    <ul className="finance-events">
      <li>
        <CalendarDays size={17} aria-hidden />
        <div>
          Loan payment<small>05 Jul 2026 · ₹10,300</small>
        </div>
      </li>
      <li>
        <CalendarDays size={17} aria-hidden />
        <div>
          Health premium<small>12 Jul 2026 · ₹1,200</small>
        </div>
      </li>
    </ul>
  ) : (
    <p>No events scheduled for this opening profile.</p>
  );
}
export function AllocationChart({ summary }: { summary: Summary }) {
  const holdings = Object.entries(summary.assets).map(([label, amount]) => ({
    label,
    amount,
    value: Number(amount),
  }));
  const colors = [
    "var(--chart-accent)",
    "var(--comparison)",
    "var(--ink-positive)",
    "var(--ink-warning)",
    "var(--ink-negative)",
  ];
  return (
    <div className="asset-mix">
      {holdings.some((asset) => asset.value > 0) && (
        <div inert>
          <PieChart width={148} height={148} accessibilityLayer={false}>
            <Pie
              rootTabIndex={-1}
              data={holdings}
              dataKey="value"
              nameKey="label"
              innerRadius={46}
              outerRadius={70}
              stroke="var(--surface)"
              isAnimationActive={false}
            >
              {holdings.map((asset, index) => (
                <Cell key={asset.label} fill={colors[index]} />
              ))}
            </Pie>
          </PieChart>
        </div>
      )}
      <dl>
        {holdings.map((asset, index) => (
          <div key={asset.label}>
            <dt>
              <i style={{ background: colors[index] }} />
              {asset.label}
            </dt>
            <dd>
              <Money amount={asset.amount} />
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
export function Dashboard({
  context,
  summary,
  overview,
}: {
  context: Context;
  summary: Summary;
  overview?: Overview;
}) {
  const demo = context.id === "example";
  const wallet = overview?.wallet;
  const hasBalances = !context.current || !!wallet;
  const metrics = [
    {
      name: "Net worth",
      amount: summary.net_worth,
      Icon: Scale,
      href: "/profile",
    },
    {
      name: "Available cash",
      amount: summary.cash,
      Icon: Wallet,
      href: "/budget",
    },
    {
      name: "Investments",
      amount: summary.investments,
      Icon: ChartPie,
      href: "/markets/portfolio",
    },
    { name: "Debt", amount: summary.debt, Icon: Landmark, href: "/debt" },
  ];
  return (
    <div className="finance-grid">
      {hasBalances && (
        <div className="metrics">
          {metrics.map(({ name, amount, Icon, href }) => (
            <Link key={name} href={href}>
              <span>
                <Icon aria-hidden size={17} />
                {name}
              </span>
              <strong>
                <Money amount={amount} />
              </strong>
            </Link>
          ))}
        </div>
      )}
      <section className="panel wide">
        {demo ? (
          <Plot />
        ) : context.current ? (
          <>
            <h2>Wallet cash</h2>
            {wallet && (
              <dl className="finance-list">
                <div>
                  <dt>Settled</dt>
                  <dd>
                    <Money amount={wallet.summary.settled_cash} />
                  </dd>
                </div>
                <div>
                  <dt>Reserved</dt>
                  <dd>
                    <Money amount={wallet.summary.reserved_cash} />
                  </dd>
                </div>
              </dl>
            )}
            <p>
              Monthly history and integrated trading are unavailable. Budget
              targets and projections do not change wallet balances.
            </p>
            <PanelLink href="/profile">Review accounts</PanelLink>
          </>
        ) : (
          <>
            <h2>Opening net worth</h2>
            <p>
              Starting savings less outstanding debt. Monthly history begins
              with simulation activity.
            </p>
            <PanelLink href="/profile">Review profile</PanelLink>
          </>
        )}
      </section>
      <section className="panel narrow">
        <h2>{demo ? "Financial health" : "Monthly plan · Profile inputs"}</h2>
        <dl className="finance-list">
          {[
            ["Monthly income", context.setup.income],
            ["Planned expenses", summary.expenses],
            ["Planned transfers", summary.transfers],
            ["Unallocated", summary.unallocated],
          ].map(([label, value]) => (
            <div key={label}>
              <dt>{label}</dt>
              <dd>
                <Money amount={value} />
              </dd>
            </div>
          ))}
        </dl>
        <p>
          {summary.unallocated.startsWith("-")
            ? "Your plan exceeds monthly income. Review your allocations."
            : "The remaining amount is available for other plans."}
        </p>
        <PanelLink href="/budget">Review budget</PanelLink>
      </section>
      <section className="panel half">
        {demo ? (
          <Plot flow />
        ) : (
          <>
            <h2>Monthly cash flow plan</h2>
            <p>Income after planned expenses</p>
            <strong>
              <Money amount={summary.surplus} />
            </strong>
            <p>
              Transfers move funds between accounts and are excluded from
              spending.
            </p>
          </>
        )}
      </section>
      <section className="panel half">
        <div className="panel-title">
          <h2>Asset allocation</h2>
          <PanelLink href="/markets/portfolio">Portfolio</PanelLink>
        </div>
        {hasBalances ? (
          <AllocationChart summary={summary} />
        ) : (
          <p>Open a wallet to view allocations.</p>
        )}
      </section>
      <section className="panel wide">
        <div className="panel-title">
          <h2>
            {context.current
              ? "Financial goals · Plan only"
              : "Financial goals"}
          </h2>
          <PanelLink href="/goals">Edit goals</PanelLink>
        </div>
        <GoalList context={context} summary={summary} />
      </section>
      <section className="panel narrow">
        <div className="panel-title">
          <h2>Upcoming events</h2>
          <PanelLink href="/events">Details</PanelLink>
        </div>
        <EventList example={demo} />
      </section>
      <div className="panel full">
        {demo ? (
          <DataTable
            caption="Recent transactions · June 2026"
            rows={transactions}
            rowKey={(r) => r.label}
            columns={[
              { key: "date", heading: "Date", render: (r) => r.date },
              { key: "label", heading: "Description", render: (r) => r.label },
              { key: "kind", heading: "Type", render: (r) => r.kind },
              {
                key: "amount",
                heading: "Cash change",
                numeric: true,
                render: (r) => <Money amount={r.amount} />,
              },
            ]}
          />
        ) : overview?.recent.length ? (
          <DataTable
            caption="Recent wallet transactions · Signed postings"
            rows={overview.recent}
            rowKey={(r) => r.request_id}
            columns={[
              {
                key: "revision",
                heading: "Revision",
                render: (r) => r.revision,
              },
              {
                key: "kind",
                heading: "Type",
                render: (r) => r.kind.replaceAll("_", " "),
              },
              {
                key: "postings",
                heading: "Journal",
                render: (r) =>
                  r.postings.map(([unit, bucket, value]) => (
                    <div key={unit + bucket}>
                      {bucket.replaceAll("_", " ")} · {value} {unit}
                    </div>
                  )),
              },
            ]}
          />
        ) : (
          <>
            <h2>Recent transactions</h2>
            <p>
              {context.current && !wallet
                ? "Wallet history unavailable."
                : "No transactions recorded."}
            </p>
          </>
        )}
      </div>
    </div>
  );
}
