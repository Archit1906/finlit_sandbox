import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { moneyPattern } from "../public/profiles";

type Contract = {
  id: string;
  kind: "loan" | "card";
  name: string;
  status: string;
  annual: string;
  principal: string;
  interest: string;
  due: string;
  outstanding: string;
  automatic: boolean;
  original?: string;
  emi?: string;
  remaining?: number;
  tenure?: number;
  start: number;
  limit?: string;
  available?: string;
  utilization?: string;
  percent?: string;
  floor?: string;
};
type Entry = {
  sequence: number;
  contract: string;
  name: string;
  period: number;
  kind: string;
  amount: string;
  description?: string;
  interest?: string;
  principal?: string;
  required?: string;
  new_due?: string;
  base?: string;
  automatic?: boolean;
};
export type Book = {
  principal: string;
  unassigned: string;
  interest: string;
  liabilities: string;
  dues: string;
  accounts: Contract[];
  activity: Entry[];
  warnings: string[];
};
export type DebtSummary = {
  debt?: Book;
  financing?: string;
  principal_paid?: string;
  interest_paid?: string;
  accrued?: string;
  purchases?: string;
  cash_surplus?: string;
};
type Terms = {
  action: "loan";
  principal: string;
  category: string;
  annual: string;
  funding: string;
  tenure: number;
  automatic: boolean;
};
type Draft =
  | Terms
  | {
      action: "card";
      name: string;
      limit: string;
      annual: string;
      percent: string;
      floor: string;
      automatic: boolean;
    }
  | {
      action: "purchase";
      contract: string;
      amount: string;
      description: string;
    }
  | { action: "repay"; contract: string; mode: string; amount?: string }
  | { action: "close_card"; contract: string };
export type DebtChange = Draft & { ledger_cursor: number; confirmed: true };
type Schedule = {
  emi: string;
  schedule: {
    number: number;
    principal: string;
    interest: string;
    payment: string;
    balance: string;
  }[];
};
type Props = {
  dues: import("./overview").Overview["dues"];
  book: Book;
  cursor: number;
  enabled: boolean;
  submit: (body: DebtChange) => Promise<void>;
  load: <T>(suffix: string) => Promise<T>;
};
const money = {
  required: true,
  pattern: moneyPattern,
  inputMode: "decimal" as const,
};

export function Activity({ rows }: { rows: Entry[] }) {
  return (
    <>
      {rows.map((e) => (
        <p className="bill" key={`${e.contract}-${e.period}-${e.sequence}`}>
          Period {e.period} · {e.name} · {e.kind} {e.description} · ₹{e.amount}
          {e.kind === "statement" &&
            ` outstanding · interest base ₹${e.base} · accrued ₹${e.interest} · new due ₹${e.new_due} · required ₹${e.required}`}
          {e.kind === "repayment" &&
            ` · ${e.automatic ? "Scheduled" : "Manual"} · principal ₹${e.principal} · interest ₹${e.interest}`}
        </p>
      ))}
    </>
  );
}
export function DebtPeriod({ row }: { row: DebtSummary }) {
  if (!row.debt) return null;
  return (
    <details>
      <summary>Debt statement and repayments</summary>
      <p>
        Borrowed ₹{row.financing} · Credit purchases ₹{row.purchases} · Interest
        accrued ₹{row.accrued}
      </p>
      <p>
        Principal paid ₹{row.principal_paid} · Interest paid ₹
        {row.interest_paid} · Surplus after servicing ₹{row.cash_surplus}
      </p>
      <p>
        Liabilities ₹{row.debt.liabilities} · Unpaid dues ₹{row.debt.dues}
      </p>
      <Activity rows={row.debt.activity} />
    </details>
  );
}

export function Debt({ dues, book, cursor, enabled, submit, load }: Props) {
  const [review, setReview] = useState<{
    draft: Draft;
    description: string;
    quote?: Schedule;
  }>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [mode, setMode] = useState("partial");
  async function prepare(
    event: FormEvent<HTMLFormElement>,
    contract?: Contract,
  ) {
    event.preventDefault();
    const form = event.currentTarget;
    const f = new FormData(form);
    const str = (k: string) => String(f.get(k) ?? "").trim();
    const automatic = f.has("automatic"),
      annual = str("annual"),
      amount = str("amount");
    setError("");
    setReview(undefined);
    if (form.getAttribute("name") === "loan") {
      const draft: Terms = {
        action: "loan",
        category: str("category"),
        funding: str("funding"),
        principal: str("principal"),
        annual,
        tenure: Number(str("tenure")),
        automatic,
      };
      setBusy(true);
      try {
        const quote = await load<Schedule>(
          `/emi?principal=${encodeURIComponent(draft.principal)}&annual=${encodeURIComponent(annual)}&tenure=${draft.tenure}`,
        );
        setReview({
          draft,
          quote,
          description: `${draft.funding === "opening" ? "Assign existing debt without cash" : "Receive virtual bank cash"} · ₹${draft.principal} at ${annual}% for ${draft.tenure} months. EMI ₹${quote.emi}. ${automatic ? "Authorize monthly payments." : "Manual payments only."}`,
        });
      } catch {
        setError("Check principal, rate and tenure or reopen the session.");
      } finally {
        setBusy(false);
      }
    } else if (form.getAttribute("name") === "card") {
      const draft: Draft = {
        action: "card",
        name: str("name"),
        limit: str("limit"),
        annual,
        percent: str("percent"),
        floor: str("floor"),
        automatic,
      };
      setReview({
        draft,
        description: `Open ${draft.name} with ₹${draft.limit} limit and ${annual}% annual interest. Minimum ${draft.percent}% or ₹${draft.floor}, whichever is higher, capped at the balance. ${automatic ? "Authorize minimum payments." : "Manual payments only."}`,
      });
    } else if (contract) {
      if (form.getAttribute("name") === "purchase")
        setReview({
          draft: {
            action: "purchase",
            contract: contract.id,
            amount,
            description: str("description"),
          },
          description: `Charge ₹${amount} to ${contract.name}. This adds an expense and liability without bank cash.`,
        });
      else
        setReview({
          draft: {
            action: "repay",
            contract: contract.id,
            mode,
            amount: mode === "partial" ? amount : undefined,
          },
          description: `Pay ₹${mode === "full" ? contract.outstanding : mode === "minimum" ? contract.due : amount} from bank to ${contract.name}, interest first.`,
        });
    }
  }
  function confirmation(id?: string) {
    if (
      !review ||
      ("contract" in review.draft
        ? review.draft.contract
        : review.draft.action) !== id
    )
      return null;
    return (
      <section className="bill" aria-label="Review debt command">
        <p role="status">{review.description}</p>
        {review.quote && (
          <details>
            <summary>Hypothetical amortization · full periods</summary>
            <p>
              Assumes every installment is paid on time. Actual payments appear
              in monthly history.
            </p>
            <table>
              <caption>Projected installments in INR</caption>
              <thead>
                <tr>
                  {["No.", "Paid", "Principal", "Interest", "Left"].map((k) => (
                    <th key={k} scope="col">
                      {k}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {review.quote.schedule.map((r) => (
                  <tr key={r.number}>
                    <td>{r.number}</td>
                    <td>{r.payment}</td>
                    <td>{r.principal}</td>
                    <td>{r.interest}</td>
                    <td>{r.balance}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </details>
        )}
        <ConfirmDialog
          trigger="Confirm debt action"
          title="Commit this virtual transaction?"
          description={review.description}
          confirmLabel="Commit transaction"
          onConfirm={() =>
            submit({ ...review.draft, ledger_cursor: cursor, confirmed: true })
          }
        />
      </section>
    );
  }
  return (
    <details>
      <summary>Loans and credit cards</summary>
      <p>
        Virtual liabilities ₹{book.liabilities} · Principal ₹{book.principal} (₹
        {book.unassigned} unscheduled) · Interest payable ₹{book.interest} ·
        Required dues ₹{book.dues}
      </p>
      <p>
        Fictional rates. Interest uses nominal annual rate divided by 12, on
        principal only. New credit purchases first accrue next period. Dues are
        included in liabilities.
      </p>
      {dues.map((d) => (
        <p key={d.id}>
          {d.name} · {d.id.slice(0, 6)} · Unpaid dues ₹{d.past} ·{" "}
          {d.next_boundary
            ? `Next boundary ${d.next_boundary}`
            : "No upcoming open boundary"}{" "}
          ·{" "}
          {d.installment
            ? `Contract EMI ₹${d.installment} for full periods. Final payment may differ.`
            : "Next charge unavailable until billing."}
        </p>
      ))}
      {Array.from(new Set(book.warnings)).map((w) => (
        <p key={w}>
          <strong>Practice warning</strong> · {w}
        </p>
      ))}
      {error && <p role="alert">{error}</p>}
      {enabled && (
        <>
          <details>
            <summary>Loan and EMI calculator</summary>
            <form
              name="loan"
              onChange={() => setReview(undefined)}
              onSubmit={prepare}
            >
              <fieldset disabled={busy}>
                <legend>Preview a fixed-rate loan</legend>
                <div className="clock-facts">
                  <label className="field">
                    Funding
                    <select name="funding" className="control">
                      <option value="opening">Assign opening debt</option>
                      <option value="borrow">Borrow new cash</option>
                    </select>
                  </label>
                  <label className="field">
                    Loan category
                    <select name="category" className="control">
                      {[
                        "personal",
                        "vehicle",
                        "home",
                        "education",
                        "emergency",
                      ].map((k) => (
                        <option key={k}>{k}</option>
                      ))}
                    </select>
                  </label>
                  <Field
                    label="Loan principal (₹)"
                    name="principal"
                    {...money}
                  />
                  <Field
                    label="Annual loan rate (%)"
                    name="annual"
                    {...money}
                  />
                  <Field
                    label="Tenure in months"
                    name="tenure"
                    required
                    type="number"
                    min={1}
                    max={600}
                  />
                </div>
                <label className="hub-check">
                  <input type="checkbox" name="automatic" />
                  Authorize scheduled installments
                </label>
                <Button type="submit">
                  {busy ? "Checking terms…" : "Preview loan"}
                </Button>
              </fieldset>
            </form>
            {confirmation("loan")}
          </details>
          <details>
            <summary>Open virtual credit card</summary>
            <form
              name="card"
              onChange={() => setReview(undefined)}
              onSubmit={prepare}
            >
              <div className="clock-facts">
                <Field name="name" label="Card name" required maxLength={48} />
                <Field name="limit" label="Credit limit (₹)" {...money} />
                <Field name="annual" label="Annual card rate (%)" {...money} />
                <Field
                  name="percent"
                  label="Minimum percentage"
                  defaultValue="5"
                  {...money}
                />
                <Field
                  name="floor"
                  label="Minimum floor (₹)"
                  defaultValue="500"
                  {...money}
                />
              </div>
              <label className="hub-check">
                <input type="checkbox" name="automatic" />
                Authorize minimum payments
              </label>
              <Button type="submit">Review card</Button>
            </form>
            {confirmation("card")}
          </details>
        </>
      )}
      {book.accounts.map((a) => (
        <div key={a.id} className="bill">
          <strong>
            {a.name} · {a.status} · {a.id.slice(0, 6)}
          </strong>
          <p>
            From period {a.start} · {a.annual}% annually ·{" "}
            {a.automatic ? "Scheduled" : "Manual"}
          </p>
          <p>
            Principal ₹{a.principal} · Interest ₹{a.interest} · Due ₹{a.due} ·
            Balance ₹{a.outstanding}
          </p>
          {a.kind === "loan" ? (
            <p>
              Original ₹{a.original} · EMI ₹{a.emi} · {a.remaining} of{" "}
              {a.tenure} installments left
            </p>
          ) : (
            <>
              <label className="clock-progress">
                Credit used {a.utilization}%
                <progress value={a.utilization} max={100} />
              </label>
              <p>
                Available ₹{a.available} of ₹{a.limit} · Minimum {a.percent}% or
                ₹{a.floor}
              </p>
            </>
          )}
          {enabled && a.status === "open" && (
            <>
              {a.kind === "card" && (
                <>
                  <form
                    name="purchase"
                    onChange={() => setReview(undefined)}
                    onSubmit={(e) => prepare(e, a)}
                  >
                    <Field
                      label="Purchase description"
                      required
                      maxLength={80}
                      name="description"
                    />
                    <Field
                      label="Credit purchase (₹)"
                      name="amount"
                      {...money}
                    />
                    <Button type="submit" disabled={a.available === "0.00"}>
                      Review purchase
                    </Button>
                  </form>
                  {a.outstanding === "0.00" && (
                    <Button
                      variant="secondary"
                      onClick={() =>
                        setReview({
                          draft: { action: "close_card", contract: a.id },
                          description: `Close ${a.name} with zero outstanding balance.`,
                        })
                      }
                    >
                      Close card
                    </Button>
                  )}
                </>
              )}
              {a.outstanding !== "0.00" && (
                <form
                  name="payment"
                  onChange={() => setReview(undefined)}
                  onSubmit={(e) => prepare(e, a)}
                >
                  <label className="field">
                    Repayment
                    <select
                      className="control"
                      value={mode}
                      onChange={(e) => setMode(e.target.value)}
                    >
                      <option value="partial">Partial or prepayment</option>
                      <option value="full">Full balance</option>
                      <option value="minimum">Required dues</option>
                    </select>
                  </label>
                  {mode === "partial" && (
                    <Field label="Payment (₹)" name="amount" {...money} />
                  )}
                  <Button type="submit">Review repayment</Button>
                </form>
              )}
              {confirmation(a.id)}
            </>
          )}
        </div>
      ))}
      <p>
        Current activity. Earlier statements and payments are in Income and
        expense history.
      </p>
      <Activity rows={book.activity} />
    </details>
  );
}
