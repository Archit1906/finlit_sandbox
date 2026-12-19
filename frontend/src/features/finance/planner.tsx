import { requestKey, write } from "./profiles";
import { useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { CurrencyValue as Money } from "@/components/financial/values";
import { moneyPattern } from "@/features/public/profiles";
import {
  blankGoal,
  summarize,
  planKey,
  type Context,
  type Summary,
  type Plan,
} from "./plan";

export function Planner({
  section,
  context,
  summary,
  onSave,
}: {
  section: string;
  context: Context;
  summary: Summary;
  onSave: (value: { context: Context; summary: Summary }) => void;
}) {
  const receipt = useRef<{ body: string; key: string } | null>(null);
  const budget = section === "budget";
  const [draft, setDraft] = useState<Plan>(context.plan);
  const [message, setMessage] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const rows = budget ? draft.allocations : draft.goals;
  const [keys, setKeys] = useState(() => rows.map(() => crypto.randomUUID()));
  function change(changes: Partial<Plan>) {
    setDraft({ ...draft, ...changes });
    setMessage("");
    setError("");
  }
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const labels = rows.map((row) =>
      ("name" in row ? row.name : row.category).trim().toLowerCase(),
    );
    if (labels.includes("") || new Set(labels).size !== labels.length) {
      setError("Enter a distinct name for each row.");
      return;
    }
    setPending(true);
    setError("");
    try {
      const result = await summarize(context, draft);
      if (context.current) {
        if (!context.account) throw Error("Sign in again to save this plan.");
        const saved = await write(
          context.account.session_id,
          {
            profile: context.current,
            command: { action: "plan", plan: draft },
          },
          requestKey(receipt, { version: context.current.version, draft }),
        );
        const current = {
          ...context.current,
          plan: draft,
          version: saved.version,
        };
        onSave({
          context: {
            ...context,
            current,
            account: {
              ...context.account,
              profiles: context.account.profiles.map((p) =>
                p.id === saved.id ? current : p,
              ),
            },
            plan: draft,
          },
          summary: result,
        });
        setMessage(
          "Plan saved to your account. Existing simulations stay unchanged.",
        );
        return;
      }
      const key = planKey(context.id);
      const raw = JSON.stringify(draft);
      if (
        localStorage.getItem(key) !== context.raw ||
        (context.id !== "example" &&
          !localStorage.getItem(`finlit.practice.v1.${context.id}`))
      )
        throw new Error(
          "This plan changed in another tab. Reload before editing.",
        );
      localStorage.setItem(key, raw);
      onSave({ context: { ...context, plan: draft, raw }, summary: result });
      setMessage("Plan saved in this browser.");
    } catch (reason) {
      setError(
        reason instanceof Error ? reason.message : "Unable to save the plan.",
      );
    } finally {
      setPending(false);
    }
  }
  const money = {
    inputMode: "decimal",
    pattern: moneyPattern,
    required: true,
    title: "Enter up to 12 digits and two decimal places.",
  } as const;
  return (
    <div className="finance-grid">
      <section className="panel wide">
        <h2>{budget ? "Monthly allocations" : "Savings targets"}</h2>
        <p>
          {budget
            ? "Separate spending from transfers to savings or investments. Changes apply to the monthly plan only."
            : "Enter amounts earmarked for each goal. A zero target leaves progress unset. These entries do not move funds."}
        </p>
        <form onSubmit={save}>
          <fieldset disabled={pending}>
            {budget
              ? draft.allocations.map((row, index) => {
                  function edit(values: Partial<typeof row>) {
                    change({
                      allocations: draft.allocations.map((item, i) =>
                        i === index ? { ...row, ...values } : item,
                      ),
                    });
                  }
                  return (
                    <fieldset className="plan-row" key={keys[index]}>
                      <legend>Allocation {index + 1}</legend>
                      <Field
                        required
                        label="Category"
                        maxLength={48}
                        value={row.category}
                        onChange={(e) => edit({ category: e.target.value })}
                      />
                      <label className="field">
                        Type
                        <select
                          className="control"
                          value={row.kind}
                          onChange={(e) =>
                            edit({ kind: e.target.value as typeof row.kind })
                          }
                        >
                          <option>Expense</option>
                          <option>Transfer</option>
                        </select>
                      </label>
                      <Field
                        label="Amount (₹)"
                        {...money}
                        value={row.amount}
                        onChange={(e) => edit({ amount: e.target.value })}
                      />
                      <button
                        type="button"
                        className="remove-row"
                        aria-label={`Remove allocation ${index + 1}`}
                        onClick={() => {
                          setKeys(keys.filter((key) => key !== keys[index]));
                          change({
                            allocations: draft.allocations.filter(
                              (item) => item !== row,
                            ),
                          });
                        }}
                      >
                        Remove
                      </button>
                    </fieldset>
                  );
                })
              : draft.goals.map((row, index) => {
                  function edit(values: Partial<typeof row>) {
                    change({
                      goals: draft.goals.map((item, i) =>
                        i === index ? { ...row, ...values } : item,
                      ),
                    });
                  }
                  return (
                    <fieldset key={keys[index]} className="plan-row goal-row">
                      <legend>Goal {index + 1}</legend>
                      <Field
                        label="Goal name"
                        required
                        maxLength={48}
                        value={row.name}
                        onChange={(e) => edit({ name: e.target.value })}
                      />
                      <Field
                        label="Target (₹)"
                        {...money}
                        value={row.target}
                        onChange={(e) => edit({ target: e.target.value })}
                      />
                      <Field
                        label="Saved (₹)"
                        {...money}
                        value={row.saved}
                        onChange={(e) => edit({ saved: e.target.value })}
                      />
                      <Field
                        label="Target month"
                        type="month"
                        value={row.deadline}
                        onChange={(e) => edit({ deadline: e.target.value })}
                      />
                      <button
                        type="button"
                        className="remove-row"
                        aria-label={`Remove goal ${index + 1}`}
                        onClick={() => {
                          setKeys(keys.filter((key) => key !== keys[index]));
                          change({
                            goals: draft.goals.filter((item) => item !== row),
                          });
                        }}
                      >
                        Remove
                      </button>
                    </fieldset>
                  );
                })}
            <div className="actions">
              <Button
                variant="secondary"
                disabled={rows.length >= (budget ? 40 : 20)}
                onClick={() => {
                  setKeys([...keys, crypto.randomUUID()]);
                  budget
                    ? change({
                        allocations: [
                          ...draft.allocations,
                          { category: "", kind: "Expense", amount: "0" },
                        ],
                      })
                    : change({ goals: [...draft.goals, blankGoal()] });
                }}
              >
                {budget ? "Add category" : "Add goal"}
              </Button>
              <Button type="submit">{pending ? "Saving…" : "Save plan"}</Button>
            </div>
          </fieldset>
          <div role="status">{message}</div>
          {error && <p role="alert">{error}</p>}
        </form>
      </section>
      <section className="panel narrow">
        <h2>Saved plan</h2>
        {budget ? (
          <>
            <dl className="finance-list">
              {[
                ["Income", context.setup.income],
                ["Expenses", summary.expenses],
                ["Transfers", summary.transfers],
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
            {summary.unallocated.startsWith("-") && (
              <p role="alert">Planned allocations exceed income.</p>
            )}
          </>
        ) : (
          <>
            <dl className="finance-list">
              {context.plan.goals.map((goal, index) => (
                <div key={goal.name}>
                  <dt>{goal.name}</dt>
                  <dd>
                    {summary.progress[index] === null
                      ? "No target"
                      : `${summary.progress[index]}%`}
                  </dd>
                </div>
              ))}
            </dl>
            <p>
              Progress compares saved amounts with targets. It excludes interest
              and future contributions.
            </p>
          </>
        )}
      </section>
    </div>
  );
}
