import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { moneyPattern } from "../public/profiles";
import type { Allocation } from "../finance/plan";

type Mapped = Allocation & { source: string | null };
type Row = Mapped & { id: string };
export type BudgetChange = {
  action: "budget";
  row_id?: string;
  allocation: Mapped | null;
};
export type Budget = {
  version: number;
  effective: number;
  income: string;
  expenses: string;
  transfers: string;
  allocated: string;
  unallocated: string;
  planned_net: string;
  rows: Row[];
};
export type Comparison = Omit<Budget, "rows"> & {
  remaining: string;
  over: string;
  unbudgeted: string;
  settled_arrears: string;
  current_paid: string;
  rows: (Row & {
    actual: string;
    remaining: string;
    utilization: string | null;
    over: string;
  })[];
};

function Totals({ plan }: { plan: Budget }) {
  return (
    <>
      <p>
        Plan v{plan.version} · From period {plan.effective}
      </p>
      <dl className="clock-facts">
        {Object.entries({
          Income: plan.income,
          "Expenses planned": plan.expenses,
          "Transfers planned": plan.transfers,
          "Total allocated": plan.allocated,
          "Unallocated income": plan.unallocated,
          "Planned operating surplus": plan.planned_net,
        }).map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>₹{v}</dd>
          </div>
        ))}
      </dl>
      {plan.unallocated.startsWith("-") && (
        <strong>Overallocated by ₹{plan.unallocated.slice(1)}</strong>
      )}
    </>
  );
}
export function ComparisonView({ plan }: { plan: Comparison }) {
  return (
    <details>
      <summary>Budget versus actual</summary>
      <Totals plan={plan} />
      <p>
        Remaining expense budget ₹{plan.remaining} · Overspend ₹{plan.over} ·
        Unbudgeted ₹{plan.unbudgeted}
      </p>
      <p>
        New expenses paid ₹{plan.current_paid} · Earlier obligations settled ₹
        {plan.settled_arrears}
      </p>
      {plan.rows.map((r) => (
        <div key={r.id} className="bill">
          <strong>{r.category}</strong> · {r.kind} · Planned ₹{r.amount} ·
          Actual ₹{r.actual} · Remaining ₹{r.remaining} · Over ₹{r.over} ·{" "}
          {r.utilization === null ? "No allocation" : `${r.utilization}% used`}
        </div>
      ))}
    </details>
  );
}
export function BudgetPlanner({
  plan,
  bills,
  editable,
  submit,
}: {
  plan: Budget;
  bills: { id: string; name: string }[];
  editable: boolean;
  submit: (change: BudgetChange) => Promise<void>;
}) {
  const [id, setId] = useState("");
  const selected = plan.rows.find((r) => r.id === id);
  const [kind, setKind] = useState<Allocation["kind"]>("Expense");
  const sources: Record<string, string> = {
    essential: "All other essentials",
    discretionary: "All other discretionary",
    "profile-essential": "Essential baseline only",
    "profile-discretionary": "Discretionary baseline only",
    ...Object.fromEntries(
      bills.map((i) => [i.id, `Bill · ${i.name} · ${i.id.slice(0, 6)}`]),
    ),
  };
  const transfers: Record<string, string> = {
    emergency: "Emergency reserve",
    goals: "Goal contributions",
    savings: "General savings",
  };
  return (
    <details>
      <summary>Budget planner</summary>
      <p>
        Monthly plans never move money. Map each source once. Specific bills and
        baseline mappings take precedence over their spending class. Unmapped
        payments are unbudgeted.
      </p>
      <Totals plan={plan} />
      {plan.rows.map((r) => (
        <p className="bill" key={r.id}>
          {r.category} · {r.kind} · ₹{r.amount} ·{" "}
          {r.source ? (sources[r.source] ?? transfers[r.source]) : "Unmapped"}
        </p>
      ))}
      {editable && (
        <>
          <p>
            Changes apply to the next unprocessed period. Completed statements
            keep their plans.
          </p>
          <label className="field">
            Budget category
            <select
              className="control"
              value={id}
              onChange={(e) => {
                setId(e.target.value);
                setKind(
                  plan.rows.find((r) => r.id === e.target.value)?.kind ??
                    "Expense",
                );
              }}
            >
              <option value="">Add category</option>
              {plan.rows.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.category}
                </option>
              ))}
            </select>
          </label>
          <form
            key={id}
            onSubmit={(e) => {
              e.preventDefault();
              const f = new FormData(e.currentTarget);
              void submit({
                action: "budget",
                row_id: id || undefined,
                allocation: {
                  kind,
                  category: String(f.get("category")).trim(),
                  source: String(f.get("source")) || null,
                  amount: String(f.get("amount")),
                },
              });
            }}
          >
            <div className="clock-facts">
              <Field
                name="category"
                label="Allocation name"
                required
                maxLength={48}
                defaultValue={selected?.category}
              />
              <Field
                name="amount"
                label="Planned amount (₹)"
                required
                inputMode="decimal"
                pattern={moneyPattern}
                defaultValue={selected?.amount}
              />
              <label className="field">
                Allocation type
                <select
                  className="control"
                  value={kind}
                  onChange={(e) =>
                    setKind(e.target.value as Allocation["kind"])
                  }
                >
                  <option>Expense</option>
                  <option>Transfer</option>
                </select>
              </label>
              <label className="field">
                Match payments
                <select
                  key={kind}
                  className="control"
                  name="source"
                  defaultValue={
                    selected?.kind === kind ? (selected.source ?? "") : ""
                  }
                >
                  <option value="">Unmapped</option>
                  {Object.entries(kind === "Expense" ? sources : transfers).map(
                    ([k, v]) => (
                      <option key={k} value={k}>
                        {v}
                      </option>
                    ),
                  )}
                </select>
              </label>
            </div>
            <div className="hub-actions">
              <Button type="submit">Save allocation</Button>
              {selected && (
                <Button
                  variant="secondary"
                  onClick={() =>
                    submit({ action: "budget", row_id: id, allocation: null })
                  }
                >
                  Remove allocation
                </Button>
              )}
            </div>
          </form>
        </>
      )}
    </details>
  );
}
