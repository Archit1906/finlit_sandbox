import { get, post, query } from "@/lib/api";
import { useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { requestKey, type Profile } from "./profiles";

const base = "account/wallets";
const names = {
  bank: "Primary bank",
  savings: "Savings",
  emergency: "Emergency fund",
  investment_cash: "Investment cash",
  integrated_stocks: "Integrated stocks",
  integrated_crypto: "Integrated crypto",
  liability: "Liabilities",
};
type Kind = keyof typeof names;
type Account = {
  id: string;
  kind: Kind;
  selected: boolean;
  archived: boolean;
  available: string;
  reserved: string;
  settled: string;
  outstanding: string;
  trading: string | null;
};
export type Wallet = {
  book_id: string;
  profile_version: number;
  version: number;
  revision: number;
  accounts: Account[];
  summary: Record<
    | "net_worth"
    | "available_cash"
    | "settled_cash"
    | "reserved_cash"
    | "savings"
    | "emergency_reserves"
    | "investment_cash"
    | "investment_holdings"
    | "outstanding_liabilities",
    string
  >;
};
export type Movement = {
  recorded_at: string;
  request_id: string;
  tick: number;
  revision: number;
  kind: string;
  postings: [string, string, string][];
};
type Change =
  | { action: "create"; kind: Kind }
  | { action: "select" | "archive" | "restore"; account_id: string }
  | { action: "transfer"; source: string; destination: string; amount: string };
type Open = { profile_id: string; profile_version: number };
export type Overview = { wallet: Wallet | null; recent: Movement[] };
export const overviewQuery = (id: string, version: number, session: string) =>
  query<Overview>(`${base}/overview/${id}?version=${version}`, { session });
function cash(row: Account) {
  return !row.archived && !row.trading && row.kind !== "liability";
}

export function WalletPanel({
  profile,
  session,
  linked,
}: {
  profile: Profile;
  session: string;
  linked: () => void;
}) {
  const [view, setView] = useState<Wallet | null>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [history, setHistory] = useState<Movement[]>();
  const [filter, setFilter] = useState("active");
  const [amount, setAmount] = useState("");
  const [target, setTarget] = useState("");
  const key = useRef<{ body: string; key: string } | null>(null);

  const selected = view?.accounts.find((a) => a.selected);
  const targets = view?.accounts.filter((a) => cash(a) && !a.selected) ?? [];
  const destination = targets.find((a) => a.id === target) ?? targets[0];
  const options = (Object.keys(names) as Kind[]).filter(
    (k) => !view?.accounts.some((a) => a.kind === k),
  );
  function call<T>(
    path: string,
    body?: Open | (Change & { version: number; revision: number }),
  ): Promise<T> {
    return body
      ? post<T>(
          base + path,
          { ...body, key: requestKey(key, { path, body }) },
          { session },
        )
      : get<T>(base + path, { session });
  }
  async function run(task: () => Promise<void>) {
    if (busy) return;
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await task();
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Refresh to check the last request.",
      );
    } finally {
      setBusy(false);
    }
  }
  function refresh() {
    return run(async () => {
      setHistory(undefined);
      setView(undefined);

      const list: { profile_id: string; book_id: string }[] = await call("");
      const ref = list.find((r) => r.profile_id === profile.id);
      setView(ref ? await call<Wallet>(`/${ref.book_id}`) : null);
      if (ref) linked();
    });
  }
  function change(command?: Change) {
    return run(async () => {
      if (!!view !== !!command)
        throw Error("Reload the wallet before continuing.");
      const result = await call<{
        book_id: string;
        revision: number;
        version: number;
      }>(
        view ? `/${view.book_id}` : "",
        view && command
          ? { ...command, version: view.version, revision: view.revision }
          : { profile_id: profile.id, profile_version: profile.version },
      );
      linked();
      setHistory(undefined);
      setAmount("");
      setTarget("");
      setFilter("active");
      setView(await call<Wallet>(`/${result.book_id}`));
      setMessage(view ? "Wallet updated." : "Virtual wallet opened.");
    });
  }
  function movements() {
    if (!view || !selected) return;
    const previous = history ?? [];
    return run(async () => {
      const rows: Movement[] = await call(
        `/${view.book_id}/accounts/${selected.id}/history?limit=20&after=${previous.at(-1)?.revision ?? 0}`,
      );
      setHistory([...previous, ...rows]);
      if (!rows.length) setMessage("No further transactions.");
    });
  }
  return (
    <details
      className="wallet"
      onToggle={(e) => {
        if (e.currentTarget.open) refresh();
      }}
    >
      <summary>Virtual wallet</summary>
      <p>
        Integrated life funds · Virtual INR only. Medical runs and independent
        practice balances stay separate.
      </p>
      {busy && <p role="status">Checking wallet…</p>}
      {message && <p role="status">{message}</p>}
      {error && <p role="alert">{error}</p>}
      <fieldset disabled={busy}>
        <legend className="sr-only">Wallet controls</legend>
        <Button variant="secondary" onClick={refresh}>
          Refresh wallet
        </Button>
        {view === null &&
          (profile.state === "available" ? (
            <ConfirmDialog
              trigger="Open virtual wallet"
              title="Open this profile’s wallet?"
              description={`Use version ${profile.version} once with ₹${profile.setup.savings} in the bank and ₹${profile.setup.debt} in liabilities. Later edits will leave this wallet unchanged.`}
              confirmLabel="Open wallet"
              onConfirm={() => change()}
            />
          ) : (
            <p>Restore the profile to open a wallet.</p>
          ))}
        {view && selected && (
          <>
            <h4>Wallet · Frozen profile v{view.profile_version}</h4>
            <dl className="setup-review">
              {Object.entries(view.summary).map(([name, value]) => (
                <div key={name}>
                  <dt>{name.replaceAll("_", " ")}</dt>
                  <dd>₹{value}</dd>
                </div>
              ))}
            </dl>
            <p>
              Available cash includes all four cash accounts. Transfers use only
              the selected account’s available amount.
            </p>
            <label className="field">
              Show accounts
              <select
                className="control"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              >
                <option value="active">Active</option>
                <option value="archived">Archived</option>
                <option value="all">All</option>
              </select>
            </label>
            {view.accounts
              .filter(
                (a) =>
                  filter === "all" || a.archived === (filter === "archived"),
              )
              .map((a) => (
                <div key={a.id} className="wallet-row">
                  <strong>
                    {names[a.kind]}
                    {a.selected
                      ? " · Selected"
                      : a.archived
                        ? " · Archived"
                        : ""}
                  </strong>
                  <p>
                    {a.trading
                      ? "Trading unavailable"
                      : a.kind === "liability"
                        ? `Outstanding ₹${a.outstanding}`
                        : `₹${a.available} available · ₹${a.reserved} reserved · ₹${a.settled} settled`}
                  </p>
                  <div className="actions">
                    {!a.selected && !a.archived && (
                      <Button
                        variant="secondary"
                        onClick={() =>
                          change({ action: "select", account_id: a.id })
                        }
                      >
                        Select {names[a.kind]}
                      </Button>
                    )}
                    {a.kind !== "bank" &&
                      a.kind !== "liability" &&
                      a.settled === "0.00" && (
                        <Button
                          variant="secondary"
                          onClick={() =>
                            change({
                              action: a.archived ? "restore" : "archive",
                              account_id: a.id,
                            })
                          }
                        >
                          {a.archived ? "Restore" : "Archive"} {names[a.kind]}
                        </Button>
                      )}
                  </div>
                </div>
              ))}
            {options.length > 0 && (
              <div className="actions">
                {options.map((kind) => (
                  <Button
                    key={kind}
                    variant="secondary"
                    onClick={() => change({ action: "create", kind })}
                  >
                    Add {names[kind]}
                  </Button>
                ))}
              </div>
            )}
            <h4>Selected account · {names[selected.kind]}</h4>
            {cash(selected) && destination && (
              <>
                <label className="field">
                  Transfer to
                  <select
                    className="control"
                    value={destination.id}
                    onChange={(e) => setTarget(e.target.value)}
                  >
                    {targets.map((a) => (
                      <option key={a.id} value={a.id}>
                        {names[a.kind]}
                      </option>
                    ))}
                  </select>
                </label>
                <label className="field">
                  Transfer amount (₹)
                  <input
                    className="control"
                    value={amount}
                    inputMode="decimal"
                    maxLength={21}
                    onChange={(e) => setAmount(e.target.value)}
                  />
                </label>
                {/^[0-9]{1,18}(\.[0-9]{1,2})?$/.test(amount) &&
                /[1-9]/.test(amount) ? (
                  <ConfirmDialog
                    trigger="Review transfer"
                    title="Confirm virtual transfer?"
                    description={`Move ₹${amount} from ${names[selected.kind]} to ${names[destination.kind]} instantly with no fee.`}
                    confirmLabel="Confirm transfer"
                    onConfirm={() =>
                      change({
                        action: "transfer",
                        amount,
                        source: selected.id,
                        destination: destination.id,
                      })
                    }
                  />
                ) : (
                  <small>
                    Enter a positive amount with up to two decimal places.
                  </small>
                )}
              </>
            )}
            {history?.map((m) => (
              <p key={m.revision}>
                #{m.revision} · {m.kind.replaceAll("_", " ")} ·{" "}
                {m.postings
                  .map(([unit, bucket, value]) => `${bucket} ${value} ${unit}`)
                  .join(" · ")}
              </p>
            ))}
            {(!history ||
              (history.length > 0 && history.length % 20 === 0)) && (
              <Button variant="secondary" onClick={movements}>
                {history ? "More transactions" : "View transactions"}
              </Button>
            )}
          </>
        )}
      </fieldset>
    </details>
  );
}
