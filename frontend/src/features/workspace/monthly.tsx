import {
  BudgetPlanner,
  ComparisonView,
  type Budget,
  type BudgetChange,
  type Comparison,
} from "./budget";
import { Savings, Balances, type Funds, type SavingsChange } from "./savings";
import {
  Debt,
  DebtPeriod,
  type Book,
  type DebtChange,
  type DebtSummary,
} from "./debt";
import type { Overview } from "./overview";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { EventCard, type EventChange, type EventRecord } from "./events";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";

const categories = [
  "rent",
  "electricity",
  "water",
  "internet",
  "mobile plans",
  "transportation",
  "groceries",
  "subscriptions",
  "education",
  "healthcare",
  "other",
] as const;
const types = ["salary", "freelance", "business", "other"] as const;
type Income = (typeof types)[number];
type Item = {
  name: string;
  category: (typeof categories)[number];
  amount: string;
  classification: "essential" | "discretionary";
  allocation: "included" | "additional";
  active: boolean;
  indexed: boolean;
  start: number;
  end: number | null;
};
type Scheduled = Item & { id: string };
type Totals = {
  essential: string;
  discretionary: string;
  recurring: string;
  scheduled: string;
  paid: string;
  skipped: string;
};
type Statement = EventRecord &
  Totals &
  DebtSummary & {
    budget?: Comparison;
    funds?: Funds;
    event_paid?: string;
    refund?: string;
    scheduled_savings?: string;
    manual_savings?: string;
    withdrawals?: string;
    movements?: { label: string; amount: string; posting: string }[];
    period: number;
    start: string;
    end: string;
    days: number;
    full_days: number;
    opening: string;
    income: string;
    income_type: Income;
    cumulative_income: string;
    cumulative: Totals;
    closing: string;
    outstanding: string;
    net: string;
    expenses: {
      source: string;
      due_period: number;
      name: string;
      category: string;
      classification: string;
      allocation: string;
      amount: string;
      paid: string;
      skipped: string;
      unpaid: string;
    }[];
  };
type Receipt = { revision: number; month: Statement };
export type MonthlyData = {
  pending?: Statement | null;
  budget?: Budget;
  debt?: Book;
  funds?: Funds;
  suggestions?: string[];
  assumptions: {
    essential: string;
    discretionary: string;
    income: string;
    debt: string;
  };
  schedule: Scheduled[];
  income_type: Income;
  month: Statement | null;
};
export type MonthlyChange =
  | EventChange
  | DebtChange
  | SavingsChange
  | BudgetChange
  | {
      action: "configure";
      income_type: Income;
      item?: Item;
      item_id?: string;
      confirm_additional?: boolean;
    }
  | { action: "advance"; ledger_cursor: number };
type Props = {
  overview: Overview;
  controls: React.ReactNode;
  data: MonthlyData;
  state: string;
  revision: number;
  cursor: number;
  periods: number;
  load: <T>(suffix: string) => Promise<T>;
  submit: (change: MonthlyChange) => Promise<void>;
};

function Facts({ values }: { values: Record<string, string> }) {
  return (
    <dl className="clock-facts">
      {Object.entries(values).map(([label, value]) => (
        <div key={label}>
          <dt>{label}</dt>
          <dd>₹{value}</dd>
        </div>
      ))}
    </dl>
  );
}
function Breakdown({ row }: { row: Statement }) {
  return (
    <article>
      <p>
        Period {row.period} · {row.start} to {row.end} (exclusive) · {row.days}{" "}
        of {row.full_days} days
      </p>
      <Facts
        values={{
          "Bank before processing": row.opening,
          ...(row.refund ? { Refunds: row.refund } : {}),
          ...(row.event_paid
            ? { "Event payments within essentials": row.event_paid }
            : {}),
          Skipped: row.skipped,
          [`Income · ${row.income_type}`]: row.income,
          "Essential paid": row.essential,
          "Discretionary paid": row.discretionary,
          "Recurring within payments": row.recurring,
          "New charges": row.scheduled,
          "Cash expenses paid": row.paid,
          "Operating surplus or deficit": row.net,
          [row.stage ? "Available before decision" : "Closing available"]:
            row.closing,
        }}
      />
      <p>
        Bank at processing already includes manual activity. Credit purchases
        and interest accrual are recorded separately. Debt payments and savings
        transfers are excluded from operating expenses.
      </p>
      {row.funds && (
        <>
          <p>
            Scheduled transfers ₹{row.scheduled_savings} · Manual deposits
            before processing ₹{row.manual_savings} · Withdrawals ₹
            {row.withdrawals}
          </p>
          {row.movements?.map((r) => (
            <p key={r.posting}>
              {r.label} · ₹{r.amount}
            </p>
          ))}
          <Balances funds={row.funds} />
        </>
      )}
      <DebtPeriod row={row} />
      <EventCard row={row} />
      {row.budget && <ComparisonView plan={row.budget} />}
      {row.outstanding !== "0.00" && (
        <p>
          <strong>₹{row.outstanding} unpaid essentials.</strong> Tracked
          separately from debt and excluded from net worth. Outstanding bills
          take priority next period if one remains.
        </p>
      )}
      {row.skipped !== "0.00" && (
        <p>
          ₹{row.skipped} discretionary spending skipped. This amount will not
          carry forward.
        </p>
      )}
      <details>
        <summary>Expense transactions and unpaid items</summary>
        {row.expenses.map((i) => (
          <div className="bill" key={`${i.source}/${i.due_period}`}>
            <strong>{i.name}</strong> · {i.category} · {i.classification} ·{" "}
            {i.allocation}
            <p>
              Due in period {i.due_period} ·{" "}
              {i.due_period === row.period ? "Scheduled" : "Carried"} ₹
              {i.amount} · Paid ₹{i.paid} · Unpaid ₹{i.unpaid} · Skipped ₹
              {i.skipped}
            </p>
          </div>
        ))}
      </details>
      <details>
        <summary>Cumulative cash flow through period {row.period}</summary>
        <Facts
          values={{
            Income: row.cumulative_income,
            "New charges": row.cumulative.scheduled,
            "Expenses paid": row.cumulative.paid,
            Essential: row.cumulative.essential,
            Discretionary: row.cumulative.discretionary,
            "Recurring within payments": row.cumulative.recurring,
            Skipped: row.cumulative.skipped,
          }}
        />
      </details>
    </article>
  );
}

function Setup({ data, periods, submit }: Props) {
  const [id, setId] = useState("");
  const selected = data.schedule.find((i) => i.id === id);
  const [income, setIncome] = useState(data.income_type);
  const [extra, setExtra] = useState(false);
  return (
    <details>
      <summary>Income and recurring expense setup</summary>
      <p>
        Classify the single monthly income. Save each bill separately before
        starting. The schedule then freezes.
      </p>
      <label className="field">
        Income classification
        <select
          className="control"
          value={income}
          onChange={(e) => setIncome(e.target.value as Income)}
        >
          {types.map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
      </label>
      <Button
        variant="secondary"
        onClick={() => submit({ action: "configure", income_type: income })}
      >
        Save income classification
      </Button>
      <label className="field">
        Recurring expense
        <select
          className="control"
          value={id}
          onChange={(e) => {
            setId(e.target.value);
            setExtra(
              data.schedule.find((i) => i.id === e.target.value)?.allocation ===
                "additional",
            );
          }}
        >
          <option value="">New bill</option>
          {data.schedule.map((i) => (
            <option key={i.id} value={i.id}>
              {i.name} · {i.id.slice(0, 6)}
            </option>
          ))}
        </select>
      </label>
      <form
        key={id}
        onSubmit={(e) => {
          e.preventDefault();
          const f = new FormData(e.currentTarget);
          const value = (key: string) => String(f.get(key) ?? "");
          const item: Item = {
            name: value("name").trim(),
            amount: value("amount"),
            category: value("category") as Item["category"],
            classification: value("classification") as Item["classification"],
            start: Number(value("start")),
            end: value("end") ? Number(value("end")) : null,
            active: f.has("active"),
            indexed: f.has("indexed"),
            allocation: extra ? "additional" : "included",
          };
          void submit({
            action: "configure",
            income_type: income,
            item,
            item_id: id || undefined,
            confirm_additional: f.has("confirmed"),
          });
        }}
      >
        <div className="clock-facts">
          <label className="field">
            Bill description
            <input
              className="control"
              name="name"
              required
              maxLength={60}
              defaultValue={selected?.name}
            />
          </label>
          <label className="field">
            Monthly bill (₹)
            <input
              className="control"
              name="amount"
              required
              inputMode="decimal"
              pattern="[0-9]{1,12}([.][0-9]{1,2})?"
              defaultValue={selected?.amount}
            />
          </label>
          <label className="field">
            Bill category
            <select
              className="control"
              name="category"
              defaultValue={selected?.category}
            >
              {categories.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </label>
          <label className="field">
            Spending class
            <select
              className="control"
              name="classification"
              defaultValue={selected?.classification}
            >
              <option>essential</option>
              <option>discretionary</option>
            </select>
          </label>
          <label className="field">
            First period
            <input
              className="control"
              type="number"
              name="start"
              min={1}
              max={periods}
              required
              defaultValue={selected?.start ?? 1}
            />
          </label>
          <label className="field">
            Last period (optional)
            <input
              className="control"
              type="number"
              name="end"
              min={1}
              max={periods}
              defaultValue={selected?.end ?? ""}
            />
          </label>
        </div>
        <label className="field">
          Bill treatment
          <select
            className="control"
            value={extra ? "additional" : "included"}
            onChange={(e) => setExtra(e.target.value === "additional")}
          >
            <option value="included">Included in profile total</option>
            <option value="additional">Additional expense</option>
          </select>
        </label>
        {extra && (
          <label className="hub-check">
            <input name="confirmed" type="checkbox" required />I confirm this
            increases the profile expenses.
          </label>
        )}
        <label className="hub-check">
          <input
            type="checkbox"
            name="active"
            defaultChecked={selected?.active ?? true}
          />
          Active bill
        </label>
        <label className="hub-check">
          <input
            type="checkbox"
            name="indexed"
            defaultChecked={selected?.indexed ?? true}
          />
          Apply educational inflation
        </label>
        <Button type="submit">Save recurring expense</Button>
      </form>
    </details>
  );
}

export function Monthly(props: Props) {
  const allowed = props.overview.capabilities;
  const { data, state, load, revision, cursor, submit } = props;
  const [preview, setPreview] = useState<Statement>();
  const [rows, setRows] = useState<Receipt[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const before = rows.at(-1)?.month.period;
  async function review(history: boolean) {
    setLoading(true);
    setError("");
    try {
      if (history) {
        const next = await load<Receipt[]>(
          `/statements${before ? `?before=${before}` : ""}`,
        );
        if (!before && next[0]?.month.period !== data.month?.period)
          throw Error("Session changed. Open it again.");
        setRows([...rows, ...next]);
      } else setPreview(await load<Statement>(`/preview?revision=${revision}`));
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Reopen this session to try again.",
      );
    } finally {
      setLoading(false);
    }
  }
  return (
    <section className="cashflow" aria-label="Monthly cash flow">
      <h3>Monthly cash flow</h3>
      {data.pending !== undefined && (
        <p>
          Dynamic life events · Fictional draw each period. 60% quiet, 5% per
          scenario. Ineligible draws stay quiet.
        </p>
      )}
      <section
        id="life-controls"
        tabIndex={-1}
        className="life-controls"
        aria-label="Simulation controls"
      >
        <h4>Control centre</h4>
        {props.controls}
        {state === "archived" && <p>Archived · Read only.</p>}
        {state === "paused" && <p>Resume to preview another month.</p>}
        {data.pending && (
          <>
            <p>
              Period {data.pending.period} · Income ₹{data.pending.income} ·
              Expenses paid ₹{data.pending.paid} · Available ₹
              {data.pending.closing}
            </p>
            <EventCard
              row={data.pending}
              decide={(decision_id, choice) =>
                submit({
                  action: "resolve_event",
                  decision_id,
                  choice,
                  confirmed: true,
                  ledger_cursor: cursor,
                })
              }
            />
          </>
        )}
        {loading && <p role="status">Checking journal and schedule…</p>}
        {error && <p role="alert">{error}</p>}
        {allowed.includes("preview") &&
          (preview ? (
            <div className="bill">
              <h4>Next month preview · unsaved</h4>
              <Breakdown row={preview} />
              <ConfirmDialog
                trigger="Advance Month"
                title={`Process period ${preview.period}?`}
                description={
                  "Post ₹" +
                  preview.income +
                  " income and ₹" +
                  preview.paid +
                  " payments. " +
                  (preview.funds
                    ? `Scheduled transfers ₹${preview.scheduled_savings}. `
                    : "") +
                  (preview.stage
                    ? "Save these stages and pause before savings without advancing time. Available ₹"
                    : "Closing available cash will be ₹") +
                  preview.closing +
                  ". This period cannot be undone."
                }
                confirmLabel="Confirm month"
                onConfirm={() =>
                  submit({ action: "advance", ledger_cursor: cursor })
                }
              />
            </div>
          ) : (
            <Button disabled={loading} onClick={() => review(false)}>
              Review next month
            </Button>
          ))}
      </section>
      <p>
        Virtual cash only.{" "}
        {data.debt
          ? "Unassigned debt has no interest. Start or resume to manage contracts."
          : "Opening debt stays fixed."}
      </p>
      <Facts
        values={{
          [`Net income · ${data.income_type}`]: data.assumptions.income,
          "Essential base": data.assumptions.essential,
          "Discretionary base": data.assumptions.discretionary,
          "Opening debt": data.assumptions.debt,
        }}
      />
      <div id="life-debt" tabIndex={-1}>
        {data.debt ? (
          <Debt
            book={data.debt}
            enabled={allowed.includes("debt")}
            dues={props.overview.dues}
            cursor={cursor}
            submit={submit}
            load={load}
          />
        ) : (
          <p>Start a new session for loan and card processing.</p>
        )}
      </div>
      <div id="life-budget" tabIndex={-1}>
        {data.budget ? (
          <BudgetPlanner
            plan={data.budget}
            bills={data.schedule}
            editable={allowed.includes("budget")}
            submit={submit}
          />
        ) : (
          <p>
            Original cash-flow rules. Create a new life session from the saved
            profile for integrated planning.
          </p>
        )}
      </div>
      <div id="life-savings" tabIndex={-1}>
        {data.funds ? (
          <Savings
            {...props}
            funds={data.funds}
            suggestions={data.suggestions ?? []}
          />
        ) : (
          data.budget && (
            <p>
              Budget-only version. Create a new session for savings transfers.
            </p>
          )
        )}
      </div>
      {data.schedule.map((i) => (
        <p key={i.id} className="bill">
          {i.name} · ₹{i.amount} · {i.category} · {i.classification} ·{" "}
          {i.allocation} · {i.indexed ? "indexed" : "fixed"} · periods {i.start}
          –{i.end ?? props.periods} · {i.active ? "active" : "inactive"}
        </p>
      ))}
      {allowed.includes("configure") && <Setup {...props} />}
      {state === "completed" && (
        <p role="status">Simulation complete. All periods are saved.</p>
      )}
      <div id="life-events" tabIndex={-1}>
        <h4>Life events and recovery</h4>
        {data.month?.recovery
          ?.filter((item) => item.status !== "Recovered")
          .map((item) => (
            <p className="bill" key={item.id}>
              {item.name} · Period {item.period} · Last close · Unpaid ₹
              {item.remaining} · Linked loan ₹{item.loan_balance} · Reserve gap
              ₹{item.reserve_gap}
            </p>
          ))}
        {data.pending ? (
          <p>
            {data.pending.event?.name} · ₹{data.pending.event?.amount}. Confirm
            in the control centre.
          </p>
        ) : data.pending === undefined ? (
          <p>Dynamic events are unavailable for this engine.</p>
        ) : (
          <p>
            Review the event and recovery record in each saved monthly
            statement, or filter the Decision Timeline by event.
          </p>
        )}
      </div>
      <div id="life-statement" tabIndex={-1}>
        {data.month ? (
          <>
            <h4>Last saved month</h4>
            <Breakdown
              row={{
                ...data.month,
                event_paid: props.overview.event_paid ?? undefined,
              }}
            />
          </>
        ) : (
          <p>No month has closed yet.</p>
        )}
      </div>
      {data.month && (
        <details>
          <summary>Income and expense history</summary>
          {rows.map((r) => (
            <details key={r.month.period}>
              <summary>
                Period {r.month.period} · Income ₹{r.month.income} · Paid ₹
                {r.month.paid}
              </summary>
              <Breakdown row={r.month} />
            </details>
          ))}
          {before !== 1 && (
            <Button
              disabled={loading}
              variant="secondary"
              onClick={() => review(true)}
            >
              {before ? "Earlier months" : "Load monthly history"}
            </Button>
          )}
        </details>
      )}
    </section>
  );
}
