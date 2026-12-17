import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { formatINR as inr } from "@/lib/financial-display";
import {
  call,
  type Account,
  type Quote,
  type Action,
  type Preview,
} from "./model";

export function Ticket({
  pause,
  account,
  row,
  send,
  busy,
}: {
  pause: () => void;
  account: Account;
  row: Quote;
  send: (payload: Action) => Promise<void>;
  busy: boolean;
}) {
  const [side, setSide] = useState("Buy");
  const [kind, setKind] = useState("Market");
  const [mode, setMode] = useState("Units");
  const [quantity, setQuantity] = useState("");
  const [limit, setLimit] = useState("");
  const [preview, setPreview] = useState<Preview>();
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const crypto = account.market === "crypto";
  const payload = {
    symbol: row.symbol,
    side,
    kind,
    mode,
    quantity,
    limit: kind === "Market" ? "0" : limit,
    revision: account.revision,
  };
  return (
    <section className="trade-ticket desk-panel">
      <h2>Order ticket · {row.symbol}</h2>
      <div className="desk-row">
        <span>Bid {inr(row.bid)}</span>
        <span>Ask {inr(row.ask)}</span>
      </div>
      <small>
        Bid size {row.bidSize} · Ask size {row.askSize}
      </small>
      {preview ? (
        <div>
          <h3>Review {side.toLowerCase()}</h3>
          <dl>
            {[
              ["Requested", preview.quantity],
              ["Price", inr(preview.price)],
              ["Fees", inr(preview.fee)],
              ["Order value", inr(preview.total)],
              ["Immediate fill", preview.fill?.quantity ?? "0"],
              ["Settlement", inr(preview.fill?.total ?? "0")],
              [
                "Remaining hold",
                side === "Buy" ? inr(preview.reserved) : preview.reserved,
              ],
              ["Expected", preview.status],
            ].map(([k, v]) => (
              <div className="desk-row" key={k}>
                <dt>{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
          </dl>
          <Button
            disabled={busy}
            onClick={() => send({ ...payload, action: "submit" })}
          >
            Confirm order
          </Button>{" "}
          <button
            type="button"
            disabled={busy}
            onClick={() => setPreview(undefined)}
          >
            Edit
          </button>
        </div>
      ) : (
        <form
          onSubmit={async (e) => {
            pause();
            e.preventDefault();
            setLoading(true);
            setError("");
            try {
              setPreview(
                await call<Preview>(account.market, {
                  ...payload,
                  action: "preview",
                }),
              );
            } catch (e) {
              setError(e instanceof Error ? e.message : "Preview unavailable.");
            } finally {
              setLoading(false);
            }
          }}
        >
          <fieldset disabled={loading || busy}>
            <legend className="sr-only">Virtual order</legend>
            <div className="desk-row">
              {["Buy", "Sell"].map((s) => (
                <button
                  key={s}
                  type="button"
                  aria-pressed={side === s}
                  onClick={() => setSide(s)}
                >
                  {s}
                </button>
              ))}
            </div>
            <label className="field">
              Order type
              <select
                className="control"
                value={kind}
                onChange={(e) => setKind(e.target.value)}
              >
                <option>Market</option>
                <option>Limit</option>
              </select>
            </label>
            {crypto && (
              <label className="field">
                Enter in
                <select
                  className="control"
                  value={mode}
                  onChange={(e) => {
                    setMode(e.target.value);
                    setQuantity("");
                  }}
                >
                  <option>Units</option>
                  <option>INR</option>
                </select>
              </label>
            )}
            <Field
              label={
                mode === "INR" ? "Amount (₹)" : crypto ? "Quantity" : "Shares"
              }
              required
              inputMode="decimal"
              pattern={
                crypto
                  ? mode === "Units"
                    ? "[0-9]{1,10}([.][0-9]{1,8})?"
                    : "[0-9]{1,10}([.][0-9]{1,2})?"
                  : "[0-9]{1,10}"
              }
              value={quantity}
              onFocus={pause}
              onChange={(e) => setQuantity(e.target.value)}
            />
            {kind === "Limit" && (
              <Field
                label="Limit price (₹)"
                required
                inputMode="decimal"
                pattern="[0-9]{1,10}([.][0-9]{1,2})?"
                value={limit}
                onChange={(e) => setLimit(e.target.value)}
              />
            )}
            <Button type="submit">
              {loading ? "Checking…" : "Preview order"}
            </Button>
          </fieldset>
          {error && <div role="alert">Rejected · {error}</div>}
        </form>
      )}
      <p>
        Available units {row.free} · Reserved {row.held}
      </p>
      <small>
        Instant paper settlement · No fees or slippage.{" "}
        {kind === "Market"
          ? "Unfilled units cancel."
          : "Unfilled units stay reserved until filled or cancelled."}
      </small>
    </section>
  );
}
