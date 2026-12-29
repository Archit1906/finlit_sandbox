import { ConfirmDialog } from "@/components/ui/confirm-dialog";

type Option = {
  label: string;
  paid: string;
  unpaid: string;
  bank: string;
  remaining?: string;
  annual?: string;
  tenure?: number;
  emi?: string;
  first?: number;
  last?: string;
};
type Recovery = {
  id: string;
  name: string;
  period: number;
  status: string;
  age: number;
  impact: string;
  paid: string;
  remaining: string;
  borrowed: string;
  repaid: string;
  loan_balance: string;
  depleted: string;
  reserve_gap: string;
  cash_flow: string;
  payments: { posting: string; period: number; amount: string }[];
};
export type EventRecord = {
  event?: {
    id: string;
    name: string;
    description: string;
    amount: string;
    choice: string | null;
    options: Record<string, Option>;
  };
  stage?: "event_decision";
  income_loss?: string;
  recovery?: Recovery[];
};
export type EventChange = {
  action: "resolve_event";
  decision_id: string;
  choice: string;
  ledger_cursor: number;
  confirmed: true;
};

function consequence(o: Option) {
  return [
    `Pay ₹${o.paid} now. Unpaid ₹${o.unpaid} enters the essential queue. Bank before scheduled savings ₹${o.bank}.`,
    o.remaining !== undefined ? `Source left ₹${o.remaining}.` : "",
    o.emi
      ? `Authorize a ₹${o.paid} emergency loan at ${o.annual}% nominal annually for ${o.tenure} months and automatic installments of ₹${o.emi} from period ${o.first}. Estimated final payment ₹${o.last}. Shortfalls carry forward. Debt can outlast this simulation.`
      : "",
  ].join(" ");
}
export function EventCard({
  row,
  decide,
}: {
  row: EventRecord;
  decide?: (id: string, choice: string) => Promise<void>;
}) {
  const e = row.event;
  if (!e) return null;
  return (
    <section className="panel" aria-label="Life event">
      <h4>
        {e.name} · ₹{e.amount}
      </h4>
      <p>
        {e.description} Income lost this period ₹{row.income_loss}.
      </p>
      {row.stage && (
        <p>
          {decide
            ? "Decision required. Earlier payments are saved. Choose once to finish this period."
            : "This period will pause before savings. Review the options below."}
        </p>
      )}
      {Object.entries(e.options)
        .filter(([key]) => !e.choice || e.choice === key)
        .map(([key, o]) => (
          <div key={key}>
            <p>
              <strong>
                {e.choice ? "Confirmed choice · " : ""}
                {o.label}
              </strong>{" "}
              ·{" "}
              {e.choice
                ? `Paid ₹${o.paid} · Unpaid at close ₹${o.unpaid} · Bank before scheduled savings ₹${o.bank}`
                : consequence(o)}
            </p>
            {decide && (
              <ConfirmDialog
                trigger={o.label}
                title={`${o.label}?`}
                description={`${consequence(o)} This closes the period and runs eligible savings once.`}
                confirmLabel="Confirm decision"
                onConfirm={() => decide(e.id, key)}
              />
            )}
          </div>
        ))}
      {!!row.recovery?.length && (
        <details>
          <summary>Financial recovery · at period close</summary>
          <p>
            Recovery requires cleared dues and linked debt, rebuilt emergency
            cash and nonnegative cash flow in a later unaffected period.
            Recovered records freeze at that milestone.
          </p>
          {row.recovery.map((r) => (
            <article key={r.id}>
              <h5>
                {r.name} · period {r.period} · {r.status}
              </h5>
              <p>
                {r.age} periods elapsed · Impact ₹{r.impact} · Paid ₹{r.paid} ·
                Still due ₹{r.remaining}
              </p>
              <p>
                Borrowed ₹{r.borrowed} · Repaid ₹{r.repaid} · Loan balance ₹
                {r.loan_balance}
              </p>
              <p>
                Emergency cash used ₹{r.depleted} · To restore ₹{r.reserve_gap}{" "}
                · Cash flow after debt ₹{r.cash_flow}
              </p>
              {r.payments.map((p) => (
                <p key={p.posting}>
                  Period {p.period} · Settled ₹{p.amount}
                </p>
              ))}
            </article>
          ))}
        </details>
      )}
    </section>
  );
}
