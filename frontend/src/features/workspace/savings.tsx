import { useId, useState } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { moneyPattern } from "../public/profiles";
import type { Goal } from "../finance/plan";

type Bucket = "emergency" | "savings" | "goals";
type Direction = "deposit" | "withdraw";
type Target = {
  balance: string;
  target: string;
  monthly: string;
  progress: string | null;
  remaining: string;
};
type GoalInput = Pick<Goal, "name" | "target"> & {
  monthly: string;
  deadline: string | null;
  priority: number;
  status: "active" | "paused" | "archived";
};
type GoalView = Omit<GoalInput, "status"> &
  Target & {
    id: string;
    status: GoalInput["status"] | "completed";
    overdue: boolean;
  };
export type Funds = {
  bank: string;
  savings: string;
  reserved: string;
  settled: string;
  net_worth: string;
  unallocated: string;
  earmarked: string;
  emergency: Target;
  months: number | null;
  general: string;
  goals: GoalView[];
};
type Movement = {
  posting: string;
  label: string;
  period: number;
  date: string;
  amount: string;
  direction: Direction;
  automatic: boolean;
};
export type SavingsChange =
  | {
      action: "reserve_plan";
      target: string | null;
      months: number | null;
      monthly: string;
      general: string;
    }
  | ({ action: "goal"; goal_id?: string } & GoalInput)
  | {
      action: "move";
      ledger_cursor: number;
      amount: string;
      direction: Direction;
      bucket: Bucket;
      goal_id?: string;
      confirmed: true;
    };
type Props = {
  funds: Funds;
  suggestions: string[];
  cursor: number;
  overview: { capabilities: string[] };
  submit: (change: SavingsChange) => Promise<void>;
  load: <T>(suffix: string) => Promise<T>;
};
const money = {
  pattern: moneyPattern,
  required: true,
  inputMode: "decimal" as const,
};
const choices = [
  "Higher education",
  "Vehicle",
  "Home",
  "Travel",
  "Electronics",
  "Debt repayment savings",
  "Retirement savings",
];
function Progress({ title, item }: { title: string; item: Target }) {
  return (
    <div className="bill">
      <strong>{title}</strong>
      <p>
        ₹{item.balance} of ₹{item.target} · ₹{item.remaining} remaining · ₹
        {item.monthly} requested monthly
      </p>
      {item.progress === null ? (
        <p>No target set</p>
      ) : (
        <label className="clock-progress">
          {item.progress}% funded
          <progress
            aria-label={`${title} funding`}
            value={item.progress}
            max={100}
          />
        </label>
      )}
    </div>
  );
}
function Schedules({ funds, submit, suggestions }: Props) {
  const list = useId();
  const [id, setId] = useState("");
  const [derived, setDerived] = useState(!!funds.months);
  const selected = funds.goals.find((g) => g.id === id);
  return (
    <>
      <details>
        <summary>Reserve and general savings schedule</summary>
        <p>
          The months option multiplies your original monthly essentials. This is
          a simulation assumption, not a recommendation.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            void submit({
              action: "reserve_plan",
              target: derived ? null : String(f.get("target")),
              months: derived ? Number(f.get("months")) : null,
              monthly: String(f.get("monthly")),
              general: String(f.get("general")),
            });
          }}
        >
          <label className="hub-check">
            <input
              type="checkbox"
              checked={derived}
              onChange={(e) => setDerived(e.target.checked)}
            />
            Use months of essential expenses
          </label>
          <div className="clock-facts">
            {derived ? (
              <Field
                key="months"
                label="Months of essentials"
                type="number"
                name="months"
                min={1}
                max={1200}
                defaultValue={funds.months ?? 1}
                required
              />
            ) : (
              <Field
                key="target"
                label="Emergency target (₹)"
                name="target"
                {...money}
                defaultValue={funds.months ? "" : funds.emergency.target}
              />
            )}
            <Field
              label="Monthly emergency deposit (₹)"
              name="monthly"
              {...money}
              defaultValue={funds.emergency.monthly}
            />
            <Field
              label="Monthly general savings (₹)"
              name="general"
              {...money}
              defaultValue={funds.general}
            />
          </div>
          <Button type="submit">Save savings schedule</Button>
        </form>
      </details>
      <details>
        <summary>Manage financial goals</summary>
        <p>
          Choose a name or enter your own. New goals begin empty. Smaller
          priority numbers go first, then goal ID. Withdraw all funds before
          archiving.
        </p>
        <label className="field">
          Financial goal
          <select
            className="control"
            value={id}
            onChange={(e) => setId(e.target.value)}
          >
            <option value="">New goal</option>
            {funds.goals
              .filter((g) => g.status !== "archived")
              .map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name} · {g.id.slice(0, 6)}
                </option>
              ))}
          </select>
        </label>
        <form
          key={id}
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            const value = (k: string) => String(f.get(k) ?? "");
            void submit({
              action: "goal",
              goal_id: id || undefined,
              name: value("name").trim(),
              target: value("target"),
              monthly: value("monthly"),
              priority: Number(value("priority")),
              deadline: value("deadline") || null,
              status: value("status") as GoalInput["status"],
            });
          }}
        >
          <div className="clock-facts">
            <Field
              label="Goal name"
              name="name"
              required
              maxLength={48}
              list={list}
              defaultValue={selected?.name}
            />
            <datalist id={list}>
              {Array.from(new Set([...suggestions, ...choices])).map((name) => (
                <option key={name} value={name} />
              ))}
            </datalist>
            <Field
              label="Goal target (₹)"
              name="target"
              {...money}
              defaultValue={selected?.target}
            />
            <Field
              label="Monthly goal deposit (₹)"
              name="monthly"
              {...money}
              defaultValue={selected?.monthly ?? "0"}
            />
            <Field
              label="Goal priority"
              name="priority"
              type="number"
              min={1}
              max={999}
              required
              defaultValue={selected?.priority ?? 1}
            />
            <Field
              label="Deadline (optional)"
              name="deadline"
              type="date"
              defaultValue={selected?.deadline ?? ""}
            />
            <label className="field">
              Goal status
              <select
                className="control"
                name="status"
                defaultValue={
                  selected?.status === "paused" ? "paused" : "active"
                }
              >
                <option>active</option>
                <option>paused</option>
                {selected && <option>archived</option>}
              </select>
            </label>
          </div>
          <Button type="submit">Save goal</Button>
        </form>
      </details>
    </>
  );
}
function Manual({ funds, cursor, submit }: Props) {
  const [account, setAccount] = useState("savings");
  const [direction, setDirection] = useState<Direction>("deposit");
  const [amount, setAmount] = useState("");
  const goal = funds.goals.find((g) => g.id === account);
  const label = goal
    ? `${goal.name} · ${goal.id.slice(0, 6)}`
    : account === "savings"
      ? "general savings"
      : "emergency reserve";
  return (
    <details>
      <summary>Transfer virtual cash</summary>
      <p>
        Deposits use available bank cash and stop while essential bills remain
        unpaid. Withdrawals return to the bank.
      </p>
      <div className="clock-facts">
        <label className="field">
          Savings account
          <select
            className="control"
            value={account}
            onChange={(e) => setAccount(e.target.value)}
          >
            <option value="savings">General savings</option>
            <option value="emergency">Emergency reserve</option>
            {funds.goals
              .filter((g) => g.status !== "archived")
              .map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name} · {g.id.slice(0, 6)}
                </option>
              ))}
          </select>
        </label>
        <label className="field">
          Direction
          <select
            className="control"
            value={direction}
            onChange={(e) => setDirection(e.target.value as Direction)}
          >
            <option value="deposit">Deposit</option>
            <option value="withdraw">Withdraw</option>
          </select>
        </label>
        <Field
          label="Transfer amount (₹)"
          {...money}
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
        />
      </div>
      {new RegExp(`^${moneyPattern}$`).test(amount) && /[1-9]/.test(amount) ? (
        <ConfirmDialog
          trigger="Review transfer"
          title={
            direction === "deposit" ? "Confirm deposit?" : "Confirm withdrawal?"
          }
          description={
            direction === "deposit"
              ? `Move ₹${amount} from available bank cash to ${label}.`
              : `Return ₹${amount} from ${label} to available bank cash.`
          }
          confirmLabel="Confirm transfer"
          onConfirm={() =>
            submit({
              action: "move",
              ledger_cursor: cursor,
              amount,
              direction,
              bucket: goal
                ? "goals"
                : account === "emergency"
                  ? "emergency"
                  : "savings",
              goal_id: goal?.id,
              confirmed: true,
            })
          }
        />
      ) : (
        <p>Enter a positive amount with up to two decimal places.</p>
      )}
    </details>
  );
}
export function Balances({ funds }: { funds: Funds }) {
  return (
    <dl className="clock-facts">
      {Object.entries({
        "Bank available": funds.bank,
        Reserved: funds.reserved,
        "Total savings": funds.savings,
        "Of which general": funds.unallocated,
        "Of which goals": funds.earmarked,
        Emergency: funds.emergency.balance,
        "Household cash excluding investments": funds.settled,
        "Household cash less debt, excluding investments": funds.net_worth,
      }).map(([k, v]) => (
        <div key={k}>
          <dt>{k}</dt>
          <dd>₹{v}</dd>
        </div>
      ))}
    </dl>
  );
}
export function Savings(props: Props) {
  const { funds, overview, load } = props;
  const [rows, setRows] = useState<Movement[]>([]);
  const [message, setMessage] = useState("");
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);
  async function history() {
    setBusy(true);
    setMessage("");
    try {
      const next = await load<Movement[]>(`/savings?offset=${rows.length}`);
      setRows([...rows, ...next]);
      setDone(next.length < 20);
      if (!rows.length && !next.length) setMessage("No savings transfers yet.");
    } catch {
      setMessage("Unable to load history. Reopen the session and retry.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <details>
      <summary>Savings and goals</summary>
      <Balances funds={funds} />
      <p>
        Positive monthly surplus funds the emergency reserve, then goals, then
        general savings (₹{funds.general} requested). Unpaid essentials block
        automatic contributions.
      </p>
      <Progress title="Emergency reserve" item={funds.emergency} />
      {funds.goals.map((g) => (
        <div key={g.id}>
          <Progress title={`${g.name} · ${g.status}`} item={g} />
          <p>
            Priority {g.priority} · {g.id.slice(0, 6)}{" "}
            {g.deadline && ` · Due ${g.deadline}`}{" "}
            {g.overdue && " · Past deadline"}
          </p>
        </div>
      ))}
      {overview.capabilities.includes("goals") && <Schedules {...props} />}
      {overview.capabilities.includes("move") && <Manual {...props} />}
      <details>
        <summary>Savings history</summary>
        {rows.map((r) => (
          <p className="bill" key={r.posting}>
            {r.date} · Period {r.period} · {r.label} ·{" "}
            {r.automatic ? "Scheduled" : "Manual"} {r.direction} · ₹{r.amount}
          </p>
        ))}
        {message && <p role="status">{message}</p>}
        {!done && (
          <Button disabled={busy} variant="secondary" onClick={history}>
            {busy
              ? "Loading transfers…"
              : rows.length
                ? "Earlier transfers"
                : "Load transfers"}
          </Button>
        )}
      </details>
    </details>
  );
}
