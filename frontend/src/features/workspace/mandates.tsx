import { useState } from "react";
import { Field } from "@/components/ui/field";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Evidence, type Actions, type Quote, type Order } from "./orders";
import { formatINR } from "@/lib/financial-display";

export type Mandate = {
  id: string;
  amount: string;
  start: string;
  end: string | null;
  maximum: number | null;
  count: number;
  status: string;
  occurrence: string;
  upcoming: string[];
  next_due: string | null;
  covered: boolean | null;
  executed: number;
  skipped: number;
  failed: number;
  contributed: string;
  reason?: string;
};

export function Mandates({
  actions,
  items,
  today,
  enabled,
  running,
  automatic,
}: {
  actions: Actions;
  items: Mandate[];
  today: string;
  enabled: boolean;
  running: boolean;
  automatic: boolean;
}) {
  const [result, setResult] = useState<{ order: Order; quote: Quote }>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function review(operation: string, params: Partial<Order>) {
    setError("");
    setBusy(true);
    const order: Order = {
      ...params,
      action: "sip",
      operation,
      key: crypto.randomUUID(),
      revision: actions.revision,
      ledger_cursor: actions.cursor,
    };
    try {
      setResult({ order, quote: await actions.preview(order) });
    } catch (e) {
      setError(e instanceof Error ? e.message : "Check this mandate.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <details id="investment-sips" className="bill">
      <summary>Monthly SIPs · SIM-GROVE</summary>
      <p>
        {automatic
          ? "Automatic at period close after decisions and savings. Orders use already funded investment cash even when household bills remain unpaid. Acquisitions are recorded at close."
          : "Manual processing only. Review each due contribution while running, before completing the simulation."}{" "}
        Uses investment cash and the published NAV at midnight on the due date.
        Insufficient cash skips that installment. No retries or automatic bank
        transfers.
      </p>
      {busy && <p role="status">Checking mandate…</p>}
      {error && <p role="alert">{error}</p>}
      {result ? (
        <>
          <Evidence item={result.quote.terms} />
          <Button variant="secondary" onClick={() => setResult(undefined)}>
            Back to mandates
          </Button>
          <ConfirmDialog
            title="Confirm SIP instruction"
            description="Record this change in the selected simulation? Completed installments stay unchanged."
            trigger="Confirm SIP"
            confirmLabel="Commit SIP"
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
        <fieldset disabled={busy}>
          {!items.length && <p>No monthly plans yet.</p>}
          {items.map((p, n) => (
            <div key={p.id} className="bill">
              <h4>
                Plan {n + 1} · {formatINR(p.amount)} · {p.status}
              </h4>
              <p>
                From {p.start} {p.end && `through ${p.end}`} · {p.count}{" "}
                scheduled dates processed {p.maximum && `of ${p.maximum}`}
              </p>
              <p>
                {p.executed} executed · {p.skipped} skipped · {p.failed} failed
                · Invested {formatINR(p.contributed)}
              </p>
              {p.covered !== null && (
                <p>
                  Next due {p.next_due} · {p.covered ? "Covered" : "Shortfall"}{" "}
                  using current cash for one upcoming date per active plan, in
                  date and ID order. Actual execution may differ.
                </p>
              )}
              {p.reason && <p>{p.reason}</p>}
              {p.upcoming.length > 0 && (
                <p>Scheduled dates · {p.upcoming.join(", ")}</p>
              )}
              {enabled && p.upcoming.length > 0 && (
                <>
                  {!automatic && p.status === "due" && (
                    <Button
                      disabled={!running}
                      onClick={() =>
                        void review("sip_process", {
                          mandate: p.id,
                          occurrence: p.occurrence,
                        })
                      }
                    >
                      Review due installment
                    </Button>
                  )}
                  {p.status !== "due" && (
                    <>
                      <Button
                        variant="secondary"
                        onClick={() =>
                          void review(
                            p.status === "paused" ? "sip_resume" : "sip_pause",
                            { mandate: p.id },
                          )
                        }
                      >
                        {p.status === "paused" ? "Resume SIP" : "Pause SIP"}
                      </Button>
                      <form
                        onSubmit={(e) => {
                          e.preventDefault();
                          void review("sip_modify", {
                            mandate: p.id,
                            amount: String(
                              new FormData(e.currentTarget).get("amount"),
                            ),
                          });
                        }}
                      >
                        <Field
                          name="amount"
                          inputMode="decimal"
                          required
                          label="Future installment (₹)"
                          defaultValue={p.amount}
                        />
                        <Button type="submit" variant="secondary">
                          Review future amount
                        </Button>
                      </form>
                    </>
                  )}
                  <Button
                    variant="secondary"
                    onClick={() => void review("sip_cancel", { mandate: p.id })}
                  >
                    Cancel SIP
                  </Button>
                </>
              )}
            </div>
          ))}
          {enabled && (
            <form
              onSubmit={(e) => {
                e.preventDefault();
                const f = new FormData(e.currentTarget);
                void review("sip_create", {
                  amount: String(f.get("amount")),
                  start: String(f.get("start")),
                  end: String(f.get("end")) || undefined,
                  maximum: Number(f.get("maximum")) || undefined,
                });
              }}
            >
              <Field
                required
                name="amount"
                inputMode="decimal"
                label="Monthly SIP amount (₹)"
                hint="Minimum ₹500"
              />
              <Field
                required
                name="start"
                type="date"
                min={today}
                defaultValue={today}
                label="First SIP date"
              />
              <Field
                name="end"
                type="date"
                min={today}
                label="Last date (optional)"
              />
              <Field
                name="maximum"
                type="number"
                min="1"
                max="1201"
                label="Maximum installments (optional)"
              />
              <Button type="submit">Review new SIP</Button>
            </form>
          )}
        </fieldset>
      )}
    </details>
  );
}
