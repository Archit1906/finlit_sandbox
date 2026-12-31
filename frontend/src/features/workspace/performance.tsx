import { useState } from "react";
import { Button } from "@/components/ui/button";
import { formatINR } from "@/lib/financial-display";
import type { AnalysisProps } from "./activity";
import { names } from "./orders";

type Holding = {
  name: string;
  symbol: string;
  average: string | null;
  instrument: string;
  category: string;
  quantity: string;
  basis: string;
  market_value: string | null;
  unrealized: string | null;
  unrealized_percent: string | null;
  allocation: string | null;
  observation: { published: string; effective: string; value: string } | null;
  lots: { id: string; date: string; quantity: string; basis: string }[];
};
export type Mark = {
  dataset: string;
  holding_value: string | null;
  net_contributions: string;
  cutoff: string;
  revision: number;
  missing: string[];
  subtotal: string;
  value: string | null;
  net: string | null;
  unrealized: string | null;
  realized: string;
  basis: string;
  deposits: string;
  withdrawals: string;
  fees: string;
  income: string;
  holdings: Holding[];
  allocation: { label: string; value: string; percent: string | null }[];
};
type History = { items: Mark[]; more: boolean };
function cash(n: string | null) {
  return n === null ? "Unavailable" : formatINR(n);
}
function pct(n: string | null) {
  return n === null ? "Unavailable" : `${n}%`;
}
function Flow({ m }: { m: Mark }) {
  return (
    <dl className="clock-facts">
      {Object.entries({
        "Account value": m.value,
        "Holdings market value": m.holding_value,
        "Net contributions": m.net_contributions,
        "Net investment result": m.net,
        "Remaining basis": m.basis,
        "Unrealized P&L": m.unrealized,
        "Realized P&L": m.realized,
        Deposits: m.deposits,
        Withdrawals: m.withdrawals,
        Fees: m.fees,
        "Investment income": m.income,
      }).map(([name, value]) => (
        <div key={name}>
          <dt>{name}</dt>
          <dd>{cash(value)}</dd>
        </div>
      ))}
    </dl>
  );
}

function HistoryView({ load, revision }: AnalysisProps) {
  const [page, setPage] = useState<History>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  async function earlier() {
    setError(false);
    setBusy(true);
    const before = page?.items[0]?.revision;
    try {
      const data = await load<History>(
        `/performance?revision=${revision}${before ? `&before=${before}` : ""}`,
      );
      setPage({ ...data, items: [...data.items, ...(page?.items ?? [])] });
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }
  const [from, setFrom] = useState("");
  const [until, setUntil] = useState("");
  const [metric, choose] = useState<
    "value" | "holding_value" | "basis" | "net"
  >("value");
  const items = (page?.items ?? []).filter(
    (m) =>
      (!from || m.cutoff.slice(0, 10) >= from) &&
      (!until || m.cutoff.slice(0, 10) <= until),
  );
  const values = items.map((m) => Number(m[metric]));
  const low = Math.min(...values),
    high = Math.max(...values);
  return (
    <details
      onToggle={(e) => {
        if (e.currentTarget.open && !page && !busy && !error) void earlier();
      }}
    >
      <summary>Portfolio value history</summary>
      {busy && <p role="status">Verifying history…</p>}
      {error && (
        <p role="alert">
          Could not verify history. Retry or reopen this session.
        </p>
      )}
      {page && (
        <>
          <p>
            Filter loaded checkpoints by simulated date. Each step is a
            revision, including changes on the same day.
          </p>
          <div className="instrument-filter">
            <label className="field">
              From date
              <input
                className="control"
                type="date"
                value={from}
                onChange={(e) => setFrom(e.target.value)}
              />
            </label>
            <label className="field">
              Through date
              <input
                className="control"
                type="date"
                value={until}
                onChange={(e) => setUntil(e.target.value)}
              />
            </label>
            <label className="field">
              Chart series
              <select
                className="control"
                value={metric}
                onChange={(e) => choose(e.target.value as typeof metric)}
              >
                <option value="value">Account value</option>
                <option value="holding_value">Holdings market value</option>
                <option value="basis">Remaining cost</option>
                <option value="net">Net result</option>
              </select>
            </label>
          </div>
          {from && until && from > until ? (
            <p role="alert">Choose an end date on or after the start.</p>
          ) : !items.length ? (
            <p>No matching checkpoints loaded.</p>
          ) : null}
        </>
      )}
      {items.length > 1 && items.every((m) => m[metric] !== null) && (
        <figure className="market-trend">
          <figcaption>
            {metric.replace("_", " ")} by checkpoint · {cash(items[0][metric])}{" "}
            to {cash(items[items.length - 1][metric])}. Account value includes
            transfers.
          </figcaption>
          <svg
            viewBox="0 0 300 80"
            role="img"
            aria-label="Investment value by revision. Exact amounts follow."
          >
            <polyline
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              points={values
                .map(
                  (v, i) =>
                    `${4 + (292 * i) / (values.length - 1)},${high === low ? 40 : 75 - (70 * (v - low)) / (high - low)}`,
                )
                .join(" ")}
            />
          </svg>
        </figure>
      )}
      {items.map((m) => (
        <details key={m.revision}>
          <summary>
            Revision {m.revision} · {m.cutoff.slice(0, 10)} · {cash(m.value)}
          </summary>
          {m.missing.length > 0 && (
            <p>
              Incomplete · {m.missing.join(", ")} · Supported subtotal{" "}
              {cash(m.subtotal)}
            </p>
          )}
          <Flow m={m} />
          {m.holdings.map((h) => (
            <p key={h.instrument}>
              {h.symbol} · {cash(h.market_value)} · {pct(h.allocation)}
            </p>
          ))}
          {m.allocation.map((a) => (
            <p key={a.label}>
              {a.label} · {cash(a.value)} · {pct(a.percent)}
            </p>
          ))}
        </details>
      ))}
      {(page?.more || error) && (
        <Button onClick={() => void earlier()} disabled={busy}>
          {error ? "Retry history" : "Earlier valuations"}
        </Button>
      )}
    </details>
  );
}

export function Performance({
  mark: m,
  ...props
}: AnalysisProps & { mark: Mark }) {
  return (
    <section aria-label="Portfolio valuation">
      <h4>
        {m.dataset} · Synthetic valuation · {m.cutoff.slice(0, 10)} midnight IST
      </h4>
      {m.missing.length > 0 && (
        <p role="status">
          Incomplete coverage · {m.missing.map((k) => names[k]).join(", ")}{" "}
          unavailable. Supported subtotal {cash(m.subtotal)}.
        </p>
      )}
      <Flow m={m} />
      <p>
        Net result is account value plus withdrawals less deposits. Holding
        percentages measure unrealized change on remaining cost.
      </p>
      <h4 id="investment-results" tabIndex={-1}>
        Allocation by asset class
      </h4>
      {m.allocation.map((a) => (
        <div key={a.label} className="allocation-row">
          <span>
            {a.label} · {cash(a.value)} · {pct(a.percent)}
          </span>
          {a.percent !== null && (
            <meter
              aria-label={a.label}
              min={0}
              max={100}
              value={Number(a.percent)}
            />
          )}
        </div>
      ))}
      {m.holdings.map((h) => (
        <details key={h.instrument}>
          <summary>
            {names[h.instrument]} · {cash(h.market_value)} · {pct(h.allocation)}{" "}
            of account
          </summary>
          <p>
            Unrealized P&L {cash(h.unrealized)} · Unrealized return{" "}
            {pct(h.unrealized_percent)}
          </p>
          {h.observation && (
            <p>
              Reference {cash(h.observation.value)} · Effective{" "}
              {h.observation.effective} · Published {h.observation.published}
            </p>
          )}
          <h4>Remaining FIFO lots</h4>
          {h.lots.map((l) => (
            <p key={l.id}>
              {l.date} · {l.quantity} units · {cash(l.basis)} · {l.id}
            </p>
          ))}
        </details>
      ))}
      <HistoryView {...props} />
    </section>
  );
}
