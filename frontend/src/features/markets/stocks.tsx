import Link from "next/link";
import { useState } from "react";
import { formatChange, formatINR } from "@/lib/financial-display";
import type { Account, Quote } from "./model";

export function Stocks({
  account,
  row,
  pick,
  section,
}: {
  account: Account;
  row: Quote;
  pick: (s: string) => void;
  section: string;
}) {
  const [sector, setSector] = useState("");
  const [direction, setDirection] = useState("All");
  const [pe, setPe] = useState("");
  const data = account.research;
  if (!data || !row.pe) return null;
  const ranked = [...account.quotes].sort(
    (a, b) => Number(b.change) - Number(a.change),
  );
  const filtered = ranked.filter(
    (q) =>
      (!sector || sector === q.group) &&
      (!pe || Number(q.pe) <= Number(pe)) &&
      (direction === "All" ||
        (direction === "Gainers"
          ? Number(q.change) > 0
          : Number(q.change) < 0)),
  );
  return (
    <div className="research">
      <div className="desk-row">
        <strong>Practice 6 · {data.index}</strong>
        <span>09:15–15:30 IST</span>
      </div>
      <small>Equal-weight index · 1,000 at open · Fictional companies</small>
      <div className="desk-row">
        {[ranked[0], ranked[ranked.length - 1]].map((q) => (
          <button key={q.symbol} type="button" onClick={() => pick(q.symbol)}>
            {q.symbol} {formatChange(q.change)}
          </button>
        ))}
      </div>
      <details open={section === "screener"}>
        <summary>Stock screener</summary>
        <div className="screen-controls">
          <label>
            Sector
            <select
              className="control"
              value={sector}
              onChange={(e) => setSector(e.target.value)}
            >
              <option value="">All sectors</option>
              {Array.from(new Set(ranked.map((q) => q.group))).map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <label>
            Direction
            <select
              className="control"
              value={direction}
              onChange={(e) => setDirection(e.target.value)}
            >
              <option>All</option>
              <option>Gainers</option>
              <option>Losers</option>
            </select>
          </label>
          <label>
            Maximum P/E
            <input
              className="control"
              type="number"
              min="0"
              step="0.01"
              value={pe}
              onChange={(e) => setPe(e.target.value)}
            />
          </label>
        </div>
        {!filtered.length && <p>No matches. Try widening your filters.</p>}
        {filtered.map((q) => (
          <div className="desk-row record" key={q.symbol}>
            <button type="button" onClick={() => pick(q.symbol)}>
              {q.symbol}
            </button>
            <span>{q.group}</span>
            <span>{q.pe}×</span>
            <span>{formatChange(q.change)}</span>
            <Link href={`/markets/stocks/${q.symbol}`}>Open {q.symbol}</Link>
          </div>
        ))}
      </details>
      <details>
        <summary>Fundamentals · {row.symbol}</summary>
        <small>Illustrative annual inputs published {data.reportsAt}</small>
        <dl>
          {[
            ["Sector", row.group],
            ["Market cap", formatINR(row.cap ?? "0")],
            ["Earnings per share", formatINR(row.eps ?? "0")],
            ["Price / earnings", row.pe],
            ["Price / book", row.pb],
            ["Dividend yield", `${row.yieldPct}%`],
          ].map(([k, v]) => (
            <div className="desk-row record" key={k}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>
      </details>
      <details>
        <summary>Session news</summary>
        {data.news.map((n) => (
          <p key={n.time}>
            <small>{n.time}</small> {n.text}
          </p>
        ))}
      </details>
      <small>
        Quote samples only. Volume, candles and backtesting are unavailable.
      </small>
    </div>
  );
}
