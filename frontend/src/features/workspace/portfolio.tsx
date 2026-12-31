import { Holdings, Journal, type Selection } from "./investment-desk";
import { Performance, type Mark } from "./performance";
import { Mandates, type Mandate } from "./mandates";
import { Orders, type Terms, type Actions } from "./orders";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { formatINR } from "@/lib/financial-display";
import type { AnalysisProps } from "./activity";

type PortfolioData = {
  engine: string;
  valuation: Mark | null;
  mandates: Mandate[];
  session_date: string;
  running: boolean;
  status: "unsupported" | "uninitialized" | "fixture" | "active";
  execution: boolean;
  receipts: Terms[];
  investment_cash: string | null;
  reserved_cash: string | null;
  pending: string | null;
  positions: {
    instrument: string;
    category: string;
    quantity: string;
    available: string;
    reserved: string;
    basis: string;
  }[];
  transactions: {
    request_id: string;
    cursor: number;
    effective: string;
    kind: string;
    instrument: string | null;
    amount: string | null;
    quantity: string | null;
  }[];
  more: boolean;
};

export function Portfolio({
  load,
  revision,
  initial,
  select,
  actions,
}: AnalysisProps & {
  initial?: Selection;
  select: (id: string, side: Selection["side"]) => void;
  actions: Actions;
}) {
  const [data, setData] = useState<PortfolioData>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function read() {
    setBusy(true);
    setError("");
    try {
      const cursor =
        data?.receipts.at(-1)?.revision ?? data?.transactions.at(-1)?.cursor;
      const result = await load<PortfolioData>(
        `/portfolio?revision=${revision}${cursor ? `&before=${cursor}` : ""}`,
      );
      setData({
        ...result,
        receipts: [...(data?.receipts ?? []), ...result.receipts],
        transactions: [...(data?.transactions ?? []), ...result.transactions],
      });
    } catch {
      setError(
        "Unable to verify this portfolio. Retry or reopen the session if it changed.",
      );
    } finally {
      setBusy(false);
    }
  }
  function browse() {
    const target = document.getElementById("life-marketplace");
    if (target instanceof HTMLDetailsElement) {
      target.open = true;
      target.focus();
      target.scrollIntoView({ block: "start" });
    }
  }
  return (
    <details
      className="cashflow"
      id="life-portfolio"
      tabIndex={-1}
      onToggle={(e) => {
        if (e.currentTarget.open && !busy && !error && !data) void read();
      }}
    >
      <summary>Life investment portfolio</summary>
      {busy && <p role="status">Checking the simulation book…</p>}
      {error && <p role="alert">{error}</p>}
      {data && (
        <>
          <p>
            {data.engine} ·{" "}
            {data.status === "unsupported"
              ? "Investment accounts are unavailable for this engine."
              : data.status === "fixture"
                ? "Isolated accounting fixture"
                : data.status === "active"
                  ? "Active virtual account"
                  : "Account not initialized"}
          </p>
          <p>
            {!data.execution && "Investment execution is disabled."}{" "}
            {!data.valuation && "Valuation unavailable."} Independent stock
            practice is separate.
          </p>
          {data.valuation && (
            <>
              <nav
                className="investment-links"
                aria-label="Investment workspace"
              >
                <Button variant="secondary" onClick={browse}>
                  Marketplace
                </Button>
                {Object.entries({
                  "investment-holdings": "Holdings",
                  "investment-sips": "SIP plans",
                  "investment-results": "Analytics",
                  "investment-history": "Journal",
                  ...(data.execution ? { "investment-orders": "Orders" } : {}),
                }).map(([id, title]) => (
                  <Button
                    key={id}
                    variant="secondary"
                    onClick={() => {
                      const el = document.getElementById(id);
                      if (el instanceof HTMLDetailsElement) el.open = true;
                      (el?.querySelector("summary") &&
                      el instanceof HTMLDetailsElement
                        ? el.querySelector("summary")
                        : el
                      )?.focus();
                      el?.scrollIntoView({ block: "start" });
                    }}
                  >
                    {title}
                  </Button>
                ))}
              </nav>
              <h4>Investment overview</h4>
              <p>
                {data.engine === "life-session-v9" ? "Automatic" : "Manual"}{" "}
                SIPs · {data.mandates.filter((x) => x.covered !== null).length}{" "}
                active · Next dates{" "}
                {data.mandates
                  .filter((x) => x.covered !== null)
                  .map((x) => x.next_due)
                  .sort()
                  .slice(0, 3)
                  .join(", ") || "None"}
              </p>
            </>
          )}
          <dl className="clock-facts">
            {Object.entries({
              "Investment cash": data.investment_cash,
              "Reserved cash": data.reserved_cash,
              "Pending settlement": data.pending,
            }).map(([label, value]) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value === null ? "Unavailable" : formatINR(value)}</dd>
              </div>
            ))}
          </dl>
          {data.valuation && (
            <Performance
              load={load}
              revision={revision}
              mark={data.valuation}
            />
          )}
          {data.execution && (
            <Orders
              key={initial?.serial}
              active={data.status === "active"}
              initial={initial}
              actions={actions}
            />
          )}
          {data.status === "active" && (
            <Mandates
              actions={actions}
              items={data.mandates}
              today={data.session_date}
              enabled={data.execution}
              running={data.running}
              automatic={data.engine === "life-session-v9"}
            />
          )}
          {data.valuation ? (
            <Holdings
              mark={data.valuation}
              positions={data.positions}
              select={data.execution ? select : undefined}
            />
          ) : (
            <p>No integrated holdings recorded.</p>
          )}
          <Button onClick={browse} variant="secondary">
            Explore marketplace
          </Button>

          {!!data.receipts.length && <Journal receipts={data.receipts} />}
          {!data.receipts.length && !data.transactions.length && (
            <p>No investment transactions recorded.</p>
          )}
          {data.transactions.map((t) => (
            <p key={t.request_id}>
              #{t.cursor} · {t.effective} · {t.kind.replaceAll("_", " ")}{" "}
              {t.instrument} {t.quantity} {t.amount && formatINR(t.amount)}
            </p>
          ))}
        </>
      )}
      {(error || data?.more) && (
        <Button disabled={busy} onClick={() => void read()}>
          {error ? "Retry portfolio" : "Earlier investment entries"}
        </Button>
      )}
    </details>
  );
}
