import type { Selection } from "./investment-desk";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { formatINR } from "@/lib/financial-display";

export type Order = {
  action: "invest" | "sip";
  mandate?: string;
  occurrence?: string;
  start?: string;
  end?: string;
  maximum?: number;
  key: string;
  revision: number;
  ledger_cursor: number;
  operation: string;
  instrument?: string;
  amount?: string;
  quantity?: string;
};
export type Terms = {
  operation: string;
  instrument?: string;
  amount?: string;
  quantity?: string;
  unspent?: string;
  date: string;
  revision: number;
  request: string;
  plan?: {
    amount: string;
    start: string;
    end?: string;
    maximum?: number;
    status: string;
    id: string;
  };
  boundary?: string;
  lot?: string;
  ledger?: string[];
  occurrence?: string;
  requested?: string;
  outcome?: string;
  due?: string;
  reason?: string;
  skipped?: { due: string }[];
  realized?: string;
  basis?: string;
  observation?: {
    value: string;
    published: string;
    effective: string;
    dataset: string;
  };
};
export type Quote = { terms: Terms; proof: string };
export type Actions = {
  preview: (order: Order) => Promise<Quote>;
  commit: (order: Order & { proof: string; confirmed: true }) => void;
  cursor: number;
  revision: number;
};

export const names: Record<string, string> = {
  "edu-001": "SIM-LOOM · Stock",
  "edu-002": "SIM-GROVE · Mutual fund",
  "edu-003": "SIM-ARC · ETF",
  "edu-006": "SIM-DUNE · Gold",
};
export function Evidence({ item: t }: { item: Terms }) {
  return (
    <div className="bill">
      <strong>
        {t.date} · {t.operation} {t.instrument && names[t.instrument]}{" "}
        {t.amount && formatINR(t.amount)}
      </strong>
      {t.plan && (
        <p>
          SIM-GROVE monthly · {formatINR(t.plan.amount)} from {t.plan.start}{" "}
          {t.plan.end && `through ${t.plan.end}`}{" "}
          {t.plan.maximum && `· Up to ${t.plan.maximum} dates`} ·{" "}
          {t.plan.status} · {t.plan.id}
        </p>
      )}
      {t.due && (
        <p>
          Due {t.due} · {t.outcome} {t.reason}{" "}
          {t.requested && ` · Requested ${formatINR(t.requested)}`}{" "}
          {t.boundary && ` · Processed at close ${t.boundary}`}
        </p>
      )}
      {t.skipped?.map((x) => (
        <p key={x.due}>{x.due} · Skipped while paused</p>
      ))}
      {t.quantity && (
        <p>
          Units · {t.quantity}{" "}
          {t.unspent && ` · Unspent ${formatINR(t.unspent)}`}
        </p>
      )}
      {t.observation && (
        <p>
          Synthetic reference · {formatINR(t.observation.value)} ·{" "}
          {t.observation.dataset} · Effective {t.observation.effective} ·
          Published {t.observation.published}
        </p>
      )}
      {t.basis && t.realized && (
        <p>
          FIFO cost {formatINR(t.basis)} · Realized result{" "}
          {formatINR(t.realized)}
        </p>
      )}
      {t.occurrence && (
        <details>
          <summary>Installment evidence</summary>
          <p>Occurrence {t.occurrence}</p>
          {t.lot && <p>FIFO lot {t.lot}</p>}
          {t.ledger?.map((id) => (
            <p key={id}>Posting {id}</p>
          ))}
        </details>
      )}
      {t.request && (
        <small>
          Recorded · Revision {t.revision} · {t.request}
        </small>
      )}
    </div>
  );
}

export function Orders({
  active,
  actions,
  initial,
}: {
  active: boolean;
  actions: Actions;
  initial?: Selection;
}) {
  const [operation, setOp] = useState(
    active ? (initial?.side ?? "fund") : "activate",
  );
  const [instrument, choose] = useState(initial?.id ?? "edu-001");
  const [mode, setMode] = useState("amount");
  const [result, setResult] = useState<{ order: Order; quote: Quote }>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const trading = operation === "buy" || operation === "redeem";
  const quantity =
    operation === "redeem" || (operation === "buy" && mode === "quantity");
  async function review(form: HTMLFormElement) {
    const order: Order = {
      action: "invest",
      operation,
      key: crypto.randomUUID(),
      revision: actions.revision,
      ledger_cursor: actions.cursor,
    };
    if (trading) order.instrument = instrument;
    if (active)
      order[quantity ? "quantity" : "amount"] = String(
        new FormData(form).get("size") ?? "",
      );
    setBusy(true);
    setError("");
    try {
      setResult({ order, quote: await actions.preview(order) });
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Unable to preview this investment.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <section
      id="investment-orders"
      tabIndex={-1}
      aria-label="Virtual investment actions"
    >
      <h4>Transfers and orders</h4>
      <p>
        Only virtual funds. Published synthetic references, zero fees and
        immediate settlement. This simplified model does not simulate actual
        exchange or fund dealing.
      </p>
      {result ? (
        <>
          <h4>Review investment</h4>
          <Evidence item={result.quote.terms} />
          <Button variant="secondary" onClick={() => setResult(undefined)}>
            Edit request
          </Button>
          <ConfirmDialog
            title="Confirm virtual investment"
            description="Apply the reviewed instruction to this life book? This adds a permanent checkpoint."
            trigger="Confirm investment"
            confirmLabel="Commit investment"
            onConfirm={() => {
              setResult(undefined);
              actions.commit({
                ...result.order,
                proof: result.quote.proof,
                confirmed: true,
              });
            }}
          />
        </>
      ) : (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void review(e.currentTarget);
          }}
        >
          <fieldset disabled={busy}>
            {active && (
              <label className="field">
                Investment action
                <select
                  className="control"
                  value={operation}
                  onChange={(e) => setOp(e.target.value)}
                >
                  <option value="fund">Fund from bank</option>
                  <option value="withdraw">Withdraw to bank</option>
                  <option value="buy">Buy</option>
                  <option value="redeem">Redeem</option>
                </select>
              </label>
            )}
            {trading && (
              <label className="field">
                Instrument
                <select
                  className="control"
                  value={instrument}
                  onChange={(e) => choose(e.target.value)}
                >
                  {Object.entries(names).map(([id, label]) => (
                    <option key={id} value={id}>
                      {label}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {operation === "buy" && (
              <label className="field">
                Order entry
                <select
                  className="control"
                  value={mode}
                  onChange={(e) => setMode(e.target.value)}
                >
                  <option value="amount">Budget in INR</option>
                  <option value="quantity">Exact quantity</option>
                </select>
              </label>
            )}
            {active ? (
              <Field
                key={operation + mode + instrument}
                name="size"
                required
                inputMode="decimal"
                label={
                  quantity ? "Investment quantity" : "Investment amount (₹)"
                }
                hint={
                  trading
                    ? "Whole shares and ETFs. Funds and gold allow three decimals. Fund purchase minimum ₹500."
                    : undefined
                }
              />
            ) : (
              <p>Activate an empty account. No money will be transferred.</p>
            )}
            <Button type="submit">
              {busy
                ? "Checking…"
                : active
                  ? "Preview investment"
                  : "Review activation"}
            </Button>
          </fieldset>
        </form>
      )}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
