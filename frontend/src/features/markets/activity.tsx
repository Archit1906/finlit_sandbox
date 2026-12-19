import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { query } from "@/lib/api";
import { formatINR as inr } from "@/lib/financial-display";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import type { Account, Action } from "./model";

type PracticeBook = {
  book_id: string;
  context: "independent_virtual";
  revision: number;
  as_of: string;
  summary: { net_worth: string; available_cash: string; reserved_cash: string };
  journal: {
    revision: number;
    kind: string;
    time: string;
    postings: { account: string; amount: string; commodity: string }[];
  }[];
};
function VerifiedHistory({ account }: { account: Account }) {
  const { data, error, refetch } = useQuery(
    query<PracticeBook>(
      `account/wallets/practice/${account.market}?through=${account.revision}&after=${Math.max(-1, account.revision - 5)}&limit=5`,
    ),
  );
  if (error)
    return (
      <p role="alert">
        {error.message}{" "}
        <Button onClick={() => refetch()}>Retry verification</Button>
      </p>
    );
  if (!data) return <p role="status">Checking the practice journal…</p>;
  if (
    data.summary.net_worth !== account.equity ||
    data.summary.available_cash !== account.cash ||
    data.summary.reserved_cash !== account.held ||
    data.revision !== account.revision
  )
    return <p role="alert">Balances changed. Refresh the practice account.</p>;
  return (
    <details>
      <summary>Verified practice journal · Revision {data.revision}</summary>
      <p>Latest postings through {data.as_of} · Independent virtual funds</p>
      {data.journal.map((e) => (
        <p key={e.revision}>
          #{e.revision} · {e.kind} ·{" "}
          {e.postings
            .map((p) => `${p.account} ${p.amount} ${p.commodity}`)
            .join(" · ") || "No balance change"}
        </p>
      ))}
    </details>
  );
}

export function Activity({
  account,
  symbol,
  tab,
  select,
  send,
  busy,
}: {
  account: Account;
  symbol: string;
  tab: string;
  select: (t: string) => void;
  send: (a: Action) => Promise<void>;
  busy: boolean;
}) {
  const [note, setNote] = useState("");
  const holdings = account.quotes.filter(
    (q) => Number(q.free) || Number(q.held),
  );
  return (
    <section className="desk-panel activity">
      <div className="desk-tabs">
        {["Holdings", "Orders", "History", "Journal"].map((t) => (
          <button
            type="button"
            key={t}
            aria-pressed={tab === t}
            onClick={() => select(t)}
          >
            {t}
          </button>
        ))}
      </div>
      {tab === "Holdings" && (
        <div className="desk-row">
          <span>Invested {inr(account.invested)}</span>
          <span>Realized {inr(account.realized)}</span>
          <span>Unrealized {inr(account.unrealized)}</span>
        </div>
      )}
      {tab === "Holdings" &&
        (holdings.length ? (
          <table>
            <caption>Positions at displayed midpoint</caption>
            <thead>
              <tr>
                {[
                  "Symbol",
                  "Available",
                  "Reserved",
                  "Avg. cost",
                  "Mark",
                  "Value",
                ].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {holdings.map((q) => (
                <tr key={q.symbol}>
                  <th>{q.symbol}</th>
                  <td>{q.free}</td>
                  <td>{q.held}</td>
                  <td>{q.averageCost ? inr(q.averageCost) : "—"}</td>
                  <td>{inr(q.price)}</td>
                  <td>{inr(q.value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p>No positions. Preview a virtual order to begin.</p>
        ))}
      {tab === "Orders" &&
        (account.orders.length ? (
          account.orders.map((o) => (
            <div key={o.id} className="desk-row record">
              <strong>
                #{o.id} {o.side} {o.symbol}
              </strong>
              <span>
                {o.kind} · {o.quantity} @ {inr(o.price)}
              </span>
              <span>
                {o.status} · {o.remaining} unfilled
              </span>
              {["Partial", "Pending"].includes(o.status) && (
                <Button
                  disabled={busy}
                  variant="secondary"
                  onClick={() => send({ action: "cancel", order: o.id })}
                >
                  Cancel #{o.id}
                </Button>
              )}
            </div>
          ))
        ) : (
          <p>No orders in this exercise.</p>
        ))}
      {tab === "History" && <VerifiedHistory account={account} />}
      {tab === "History" &&
        (account.fills.length ? (
          account.fills.map((f) => (
            <div className="desk-row record" key={f.time + f.order}>
              <strong>
                #{f.order} {f.side} {f.symbol}
              </strong>
              <span>
                {f.quantity} × {inr(f.price)}
              </span>
              <span>{inr(f.total)}</span>
              <small>{f.time}</small>
            </div>
          ))
        ) : (
          <p>No executions yet.</p>
        ))}
      {tab === "Journal" && (
        <>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              await send({ action: "note", symbol, note });
              setNote("");
            }}
          >
            <Field
              label={`Decision note · ${symbol}`}
              maxLength={400}
              required
              value={note}
              onChange={(e) => setNote(e.target.value)}
            />
            <Button type="submit" disabled={busy || !note.trim()}>
              Save note
            </Button>
          </form>
          {account.notes.map((n) => (
            <p key={n.id}>
              <small>
                {n.time} · {n.symbol}
              </small>{" "}
              {n.note}
            </p>
          ))}
        </>
      )}
    </section>
  );
}
