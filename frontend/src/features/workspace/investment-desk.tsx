import { useState } from "react";
import { Button } from "@/components/ui/button";
import { formatINR } from "@/lib/financial-display";
import { Evidence, names, type Terms } from "./orders";
import type { Mark } from "./performance";

export type Selection = { id: string; side: "buy" | "redeem"; serial: number };
type Position = { instrument: string; available: string; reserved: string };
const money = (n: string | null) => (n === null ? "Unavailable" : formatINR(n));

export function Holdings({
  mark,
  positions,
  select,
}: {
  mark: Mark;
  positions: Position[];
  select?: (id: string, side: Selection["side"]) => void;
}) {
  const [filter, setFilter] = useState("");
  const [sort, setSort] = useState("symbol");
  const rows = mark.holdings
    .filter((h) =>
      [h.name, h.symbol, h.category]
        .join(" ")
        .toLowerCase()
        .includes(filter.trim().toLowerCase()),
    )
    .sort((a, b) =>
      sort === "symbol"
        ? a.symbol.localeCompare(b.symbol)
        : a.market_value === null
          ? Number(b.market_value !== null)
          : b.market_value === null
            ? -1
            : b.market_value.length - a.market_value.length ||
              b.market_value.localeCompare(a.market_value),
    );
  return (
    <section
      aria-label="Portfolio holdings"
      id="investment-holdings"
      tabIndex={-1}
    >
      <h4>Holdings</h4>
      <div className="instrument-filter">
        <label className="field">
          Find holdings
          <input
            className="control"
            type="search"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder="Name, symbol or class"
          />
        </label>
        <label className="field">
          Sort holdings
          <select
            className="control"
            value={sort}
            onChange={(e) => setSort(e.target.value)}
          >
            <option value="symbol">Symbol A–Z</option>
            <option value="value">Highest value first</option>
          </select>
        </label>
      </div>
      {!rows.length ? (
        <p>
          {filter
            ? "No matching holdings."
            : "No integrated holdings recorded."}
        </p>
      ) : (
        <section
          className="position-scroll"
          aria-label="Scrollable positions"
          // biome-ignore lint/a11y/noNoninteractiveTabindex: keyboard users must scroll this wide table even in read-only mode
          tabIndex={0}
        >
          <table>
            <caption>
              Recorded positions · INR · average cost is for display only.
              Redemptions use FIFO.
            </caption>
            <thead>
              <tr>
                {[
                  "Instrument",
                  "Units",
                  "Remaining cost",
                  "Synthetic reference",
                  "Market value",
                  "Unrealized P&L",
                  "Actions",
                ].map((label) => (
                  <th key={label} scope="col">
                    {label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((h) => {
                const p = positions.find((x) => x.instrument === h.instrument);
                return (
                  <tr key={h.instrument}>
                    <th scope="row">
                      {h.symbol}
                      <br />
                      {h.name}
                      <br />
                      {h.category}
                    </th>
                    <td>
                      {h.quantity}
                      <br />
                      Free {p?.available}
                      <br />
                      Held {p?.reserved}
                    </td>
                    <td>
                      {money(h.basis)}
                      <br />
                      {money(h.average)} per unit
                    </td>
                    <td>
                      {h.observation ? (
                        <>
                          {money(h.observation.value)}
                          <br />
                          Published {h.observation.published}
                        </>
                      ) : (
                        "Unavailable"
                      )}
                    </td>
                    <td>
                      {money(h.market_value)}
                      <br />
                      {h.allocation === null ? "No weight" : `${h.allocation}%`}
                    </td>
                    <td>
                      {money(h.unrealized)}
                      <br />
                      {h.unrealized_percent === null
                        ? "Unavailable"
                        : `${h.unrealized_percent}%`}
                    </td>
                    <td>
                      {select ? (
                        <>
                          <Button
                            variant="secondary"
                            onClick={() => select(h.instrument, "buy")}
                          >
                            Buy more {h.symbol}
                          </Button>
                          <Button
                            variant="secondary"
                            onClick={() => select(h.instrument, "redeem")}
                          >
                            Redeem {h.symbol}
                          </Button>
                        </>
                      ) : (
                        "Read only"
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </section>
      )}
    </section>
  );
}

export function Journal({ receipts }: { receipts: Terms[] }) {
  const [query, search] = useState("");
  const [kind, filter] = useState("");
  const matches = receipts.filter(
    (r) =>
      (!kind || r.operation.startsWith(kind) || r.outcome === kind) &&
      [
        r.operation,
        r.instrument && names[r.instrument],
        r.plan && "SIM-GROVE",
        r.outcome,
        r.reason,
        r.request,
        r.date,
        r.due,
      ]
        .join(" ")
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  );
  return (
    <section
      id="investment-history"
      tabIndex={-1}
      aria-label="Investment transactions"
    >
      <h4>Investment transactions</h4>
      <p>
        Search loaded receipts. Each fill settles immediately with zero fees.
      </p>
      <div className="instrument-filter">
        <label className="field">
          Search receipts
          <input
            type="search"
            className="control"
            value={query}
            onChange={(e) => search(e.target.value)}
          />
        </label>
        <label className="field">
          Activity
          <select
            className="control"
            value={kind}
            onChange={(e) => filter(e.target.value)}
          >
            <option value="">All activity</option>
            {[
              "fund",
              "withdraw",
              "buy",
              "redeem",
              "sip",
              "executed",
              "skipped",
              "failed",
            ].map((k) => (
              <option key={k} value={k}>
                {k}
              </option>
            ))}
          </select>
        </label>
      </div>
      {!matches.length && <p>No matching receipts loaded.</p>}
      {matches.map((r) => (
        <Evidence item={r} key={r.request} />
      ))}
    </section>
  );
}
