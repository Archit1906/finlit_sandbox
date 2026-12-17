import Link from "next/link";
import { formatChange, formatINR } from "@/lib/financial-display";
import type { Account, Quote } from "./model";
export function Crypto({
  account,
  row,
  pick,
}: {
  account: Account;
  row: Quote;
  pick: (s: string) => void;
}) {
  return (
    <div className="research">
      <div className="desk-row">
        <strong>Spot depth · {row.symbol}</strong>
        <span>Spread {formatINR(row.spread)}</span>
      </div>
      <table>
        <caption>Synthetic order book · one executable level per side</caption>
        <thead>
          <tr>
            <th>Side</th>
            <th>Price</th>
            <th>Units left</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th>Ask</th>
            <td>{formatINR(row.ask)}</td>
            <td>{row.askSize}</td>
          </tr>
          <tr>
            <th>Bid</th>
            <td>{formatINR(row.bid)}</td>
            <td>{row.bidSize}</td>
          </tr>
        </tbody>
      </table>
      <details>
        <summary>Market heatmap</summary>
        <small>
          Illustrative market cap determines tile weight. Changes since the
          first quote.
        </small>
        <div className="heatmap">
          {account.quotes.map((q) => (
            <button
              type="button"
              key={q.symbol}
              aria-pressed={q.symbol === row.symbol}
              onClick={() => pick(q.symbol)}
              style={{ flexGrow: Math.sqrt(Number(q.cap) / 1e10) }}
              data-direction={q.change.startsWith("-") ? "down" : "up"}
            >
              <strong>{q.symbol}</strong>
              {formatChange(q.change)}
            </button>
          ))}
        </div>
      </details>
      <details>
        <summary>Asset information · {row.name}</summary>
        <dl>
          {[
            ["Network", row.group],
            [
              "Illustrative supply",
              BigInt(row.supply ?? "0").toLocaleString("en-IN"),
            ],
            ["Illustrative market cap", formatINR(row.cap ?? "0")],
            ["Replay high", formatINR(row.high ?? "0")],
            ["Replay low", formatINR(row.low ?? "0")],
            ["Maximum drawdown", `${row.drawdown}%`],
            ["Share of wallet", row.weight ? `${row.weight}%` : "Unavailable"],
          ].map(([k, v]) => (
            <div className="desk-row record" key={k}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>
        <small>
          Supply figures are fictional. Live supply, volume and all-time highs
          are unavailable.
        </small>
        <Link href={`/markets/crypto/${row.symbol}`}>Open {row.symbol}</Link>
      </details>
      <div className="spot-event" role="status">
        <strong>Fictional weekend · {account.scenario}</strong>
        <p>
          {account.scenario === "Weekend sell-off"
            ? "A sudden sell-off has cut prices. Check available depth and wallet exposure before deciding whether to sell."
            : account.scenario === "Partial rebound"
              ? "Some losses have reversed. Compare realized trades with the remaining wallet value."
              : "Hourly quotes continue through the weekend. Use Next quote to advance the exercise."}
        </p>
      </div>
      <small>
        INR spot practice only. Never enter a private key or recovery phrase.
        Staking and leverage are unavailable.
      </small>
    </div>
  );
}
