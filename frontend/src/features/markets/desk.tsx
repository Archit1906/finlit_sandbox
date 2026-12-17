"use client";
import Link from "next/link";
import { useState, useEffect, type CSSProperties, type ReactNode } from "react";
import { Star } from "lucide-react";
import { formatINR as inr, formatChange } from "@/lib/financial-display";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/feedback";
import { QuoteChart } from "./quote-chart";
import { Ticket } from "./ticket";
import { Activity } from "./activity";
import {
  call,
  type Market,
  type Account,
  type Action,
  type Quote,
} from "./model";

export function Desk({
  market,
  initial = "",
  section = "",
  extra,
}: {
  market: Market;
  initial?: string;
  section?: string;
  extra?: (a: Account, q: Quote, pick: (s: string) => void) => ReactNode;
}) {
  const [account, update] = useState<Account>();
  const [symbol, setSymbol] = useState(initial);
  const [filter, search] = useState("");
  const [watch, toggle] = useState(section === "watchlists");
  const [tab, select] = useState(
    section === "orders"
      ? "Orders"
      : section === "journal"
        ? "Journal"
        : "Holdings",
  );
  const [mobile, show] = useState(
    ["orders", "journal"].includes(section) ? "Orders" : "Chart",
  );
  const [busy, lock] = useState(false);
  const [message, announce] = useState("");
  const [error, fail] = useState("");
  const [left, resizeLeft] = useState(260);
  const [right, resizeRight] = useState(320);
  const [list, displayList] = useState(true);
  const [ticket, displayTicket] = useState(true);
  useEffect(() => {
    let live = true;
    call<Account>(market)
      .then((a) => {
        if (live) update(a);
      })
      .catch(() => {
        if (live)
          fail("Practice account unavailable. Check the API and database.");
      });
    return () => {
      live = false;
    };
  }, [market]);
  if (!account)
    return error ? (
      <div role="alert">
        {error} <Button onClick={() => location.reload()}>Retry</Button>
      </div>
    ) : (
      <Skeleton label="Loading practice account…" />
    );
  const row = symbol
    ? account.quotes.find((q) => q.symbol === symbol)
    : account.quotes[0];
  if (!row)
    return (
      <p role="alert">
        Unknown instrument. <Link href="/markets">Open markets</Link>
      </p>
    );
  const revision = account.revision;
  async function send(payload: Action) {
    if (busy) return;
    lock(true);
    fail("");
    announce("");
    try {
      const next = await call<Account>(market, { ...payload, revision });
      update(next);
      if (payload.action === "submit") {
        select("Orders");
        announce(`Order #${next.orders[0].id} · ${next.orders[0].status}`);
      } else
        announce(
          (
            {
              reset: "Practice account reset",
              advance: "Next quote published",
              note: "Note saved",
              cancel: "Order cancelled",
              watch: "Watchlist updated",
            } as Record<string, string>
          )[payload.action],
        );
    } catch (e) {
      fail(
        e instanceof Error
          ? e.message
          : "Request interrupted. Refresh to verify your account.",
      );
    } finally {
      lock(false);
    }
  }
  const filtered = account.quotes.filter(
    (q) =>
      (!watch || account.watch.includes(q.symbol)) &&
      `${q.name} ${q.symbol} ${q.group}`
        .toLowerCase()
        .includes(filter.toLowerCase()),
  );
  function pick(s: string) {
    setSymbol(s);
    show("Chart");
    announce("");
  }
  return (
    <div
      className="desk"
      data-mobile={mobile}
      data-list={list}
      data-ticket={ticket}
      style={
        { "--left": `${left}px`, "--right": `${right}px` } as CSSProperties
      }
    >
      <header className="desk-row">
        <h1>{market === "stocks" ? "Stock Market" : "Crypto Market"}</h1>
        <nav aria-label="Practice accounts">
          <Link
            href="/markets?market=stocks"
            aria-current={market === "stocks" ? "page" : undefined}
          >
            Stocks
          </Link>
          <Link
            href="/markets?market=crypto"
            aria-current={market === "crypto" ? "page" : undefined}
          >
            Crypto
          </Link>
        </nav>
        <strong>Independent practice</strong>
        <ConfirmDialog
          trigger="Reset account"
          title="Reset this practice account?"
          description="Restart with ₹1,00,000. This clears this market’s current positions, orders, notes and watchlist. Previous activity remains in the server audit trail."
          confirmLabel="Reset"
          onConfirm={() => send({ action: "reset" })}
        />
      </header>
      <div className="desk-row balances">
        {[
          ["Available", account.cash],
          ["Reserved", account.held],
          ["Account value", account.equity],
          ["Total P&L", account.change],
        ].map(([label, v]) => (
          <span key={label}>
            {label} <strong>{inr(v)}</strong>
          </span>
        ))}
      </div>
      <div className="desk-row source">
        <span>
          Synthetic · {account.version} · {account.time} ·{" "}
          {market === "crypto"
            ? "24/7 spot"
            : account.end
              ? "Session closed"
              : "Session open"}
        </span>
        <Button
          variant="secondary"
          disabled={busy || account.end}
          onClick={() => send({ action: "advance" })}
        >
          {account.end ? "Replay complete" : "Next quote"}
        </Button>
        <details className="layout-options">
          <summary>Panels</summary>
          <label>
            <input
              type="checkbox"
              checked={list}
              onChange={() => displayList(!list)}
            />{" "}
            Watchlist
          </label>
          <label>
            Width
            <input
              type="range"
              min={250}
              max={280}
              value={left}
              onChange={(e) => resizeLeft(+e.target.value)}
            />
          </label>
          <label>
            <input
              type="checkbox"
              checked={ticket}
              onChange={() => displayTicket(!ticket)}
            />{" "}
            Ticket
          </label>
          <label>
            Width
            <input
              type="range"
              min={300}
              max={340}
              value={right}
              onChange={(e) => resizeRight(+e.target.value)}
            />
          </label>
          <button
            type="button"
            onClick={() => {
              resizeLeft(260);
              resizeRight(320);
              displayList(true);
              displayTicket(true);
            }}
          >
            Reset layout
          </button>
        </details>
      </div>
      <div role="status">{message}</div>
      {error && (
        <div role="alert">
          {error}{" "}
          <Button onClick={() => location.reload()}>Refresh account</Button>
        </div>
      )}
      <div className="desk-tabs mobile-tabs">
        {["Chart", "Trade", "Holdings", "Orders"].map((t) => (
          <button
            key={t}
            type="button"
            aria-pressed={mobile === t}
            onClick={() => {
              show(t);
              if (t === "Holdings" || t === "Orders") select(t);
            }}
          >
            {t}
          </button>
        ))}
      </div>
      <div className="desk-grid">
        <section className="desk-panel quote-list">
          <div className="desk-tabs">
            <button
              type="button"
              aria-pressed={!watch}
              onClick={() => toggle(false)}
            >
              All
            </button>
            <button
              type="button"
              aria-pressed={watch}
              onClick={() => toggle(true)}
            >
              Watchlist
            </button>
          </div>
          <input
            className="control"
            type="search"
            placeholder="Search instruments"
            aria-label="Search instruments"
            value={filter}
            onChange={(e) => search(e.target.value)}
          />
          {!filtered.length && <p>No matching instruments.</p>}
          {filtered.map((q) => (
            <div key={q.symbol} className="quote-line">
              <button
                type="button"
                aria-label={`Watch ${q.symbol}`}
                disabled={busy}
                aria-pressed={account.watch.includes(q.symbol)}
                onClick={() => send({ action: "watch", symbol: q.symbol })}
              >
                <Star
                  size={15}
                  fill={
                    account.watch.includes(q.symbol) ? "currentColor" : "none"
                  }
                  aria-hidden
                />
              </button>
              <button
                type="button"
                aria-pressed={q.symbol === row.symbol}
                onClick={() => pick(q.symbol)}
              >
                <strong>{q.symbol}</strong>
                <span>{inr(q.price)}</span>
                <small>{q.group}</small>
                <span
                  className={
                    q.change.startsWith("-") ? "tone-negative" : "tone-positive"
                  }
                >
                  {formatChange(q.change)}
                </span>
              </button>
            </div>
          ))}
        </section>
        <section className="desk-panel chart-panel">
          <div className="desk-row">
            <h2>{row.name}</h2>
            <strong>
              {inr(row.price)} · {formatChange(row.change)}
            </strong>
          </div>
          <QuoteChart points={row.points} symbol={row.symbol} />
          {extra?.(account, row, pick)}
        </section>
        <Ticket
          key={`${row.symbol}-${revision}`}
          account={account}
          row={row}
          send={send}
          busy={busy}
        />
        <Activity
          account={account}
          symbol={row.symbol}
          busy={busy}
          tab={tab}
          select={select}
          send={send}
        />
      </div>
      <small>
        Virtual funds only. Practice books cannot fund life runs. Access uses a
        30-day guest cookie. Use fictional notes.
      </small>
    </div>
  );
}
