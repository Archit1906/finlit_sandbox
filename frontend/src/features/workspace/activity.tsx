import { Health, type Result } from "./health";
import { useRef, useState } from "react";
import { Button } from "@/components/ui/button";

type Entry = {
  id: string;
  period: number;
  date: string;
  category: string;
  title: string;
  description: string;
  revision: number;
  status?: string;
  decision_id?: string;
  choice?: string;
  amount?: string;
  evaluation?: { facts: string[]; lessons: string[] };
  legacy_options?: string[];
  options?: Record<
    string,
    {
      label: string;
      paid: string;
      unpaid: string;
      bank: string;
      emi?: string;
      annual?: string;
      tenure?: number;
      first?: number;
      last?: string;
      remaining?: string;
    }
  >;
  comparison?: {
    name: string;
    before: string;
    after: string;
    change: string;
  }[];
  recovery?: {
    status: string;
    remaining: string;
    loan_balance: string;
    reserve_gap: string;
    repaid: string;
  };
  transactions: { id: string; kind: string; postings: string[] }[];
};
type Page = {
  items: Entry[];
  categories: string[];
  engine: string;
  total: number;
};
export type AnalysisProps = {
  revision: number;
  load: <T>(suffix: string) => Promise<T>;
};

function Details({ item: r }: { item: Entry }) {
  const recovery = r.recovery;
  return (
    <details className="bill">
      <summary>
        <strong>{r.title}</strong> {r.status && ` · ${r.status}`}
        <br />
        Period {r.period} · {r.date} · Revision {r.revision}
      </summary>
      <p>
        {r.description} {r.amount && `₹${r.amount}`}
      </p>
      {r.decision_id && <p>Decision reference {r.decision_id}</p>}
      {r.legacy_options && (
        <p>
          Recorded options · {r.legacy_options.join(", ")} · Choice{" "}
          {r.choice ?? "pending"}
        </p>
      )}
      {r.options && (
        <>
          <h4>Options at the decision</h4>
          {Object.entries(r.options).map(([id, o]) => (
            <p key={id}>
              <strong>
                {id === r.choice ? "Selected · " : ""}
                {o.label}
              </strong>{" "}
              · Pay ₹{o.paid} · Outstanding ₹{o.unpaid} · Bank ₹{o.bank}
              {o.remaining !== undefined && ` · Source left ₹${o.remaining}`}
              {o.emi &&
                ` · ${o.annual}% over ${o.tenure} months from period ${o.first} · EMI ₹${o.emi} · Projected final ₹${o.last}`}
            </p>
          ))}
        </>
      )}
      {!!r.comparison?.length && (
        <>
          <h4>Immediate impact · INR</h4>
          <p>Before → after, excluding later scheduled savings.</p>
          <dl className="clock-facts">
            {r.comparison.map((v) => (
              <div key={v.name}>
                <dt>{v.name}</dt>
                <dd>
                  {v.before} → {v.after}
                  <br />
                  Change {v.change}
                </dd>
              </div>
            ))}
          </dl>
        </>
      )}
      {r.evaluation && (
        <>
          <h4>Observed effects</h4>
          {r.evaluation.facts.map((f) => (
            <p key={f}>{f}</p>
          ))}
          {!!r.evaluation.lessons.length && (
            <>
              <h4>Educational interpretation</h4>
              {r.evaluation.lessons.map((f) => (
                <p key={f}>{f}</p>
              ))}
            </>
          )}
        </>
      )}
      {recovery && (
        <p>
          {r.category === "decision"
            ? "Latest closed recovery"
            : "Recovery at this close"}{" "}
          · {recovery.status} · Bill due ₹{recovery.remaining} · Loan balance ₹
          {recovery.loan_balance} · Repaid ₹{recovery.repaid} · Reserve gap ₹
          {recovery.reserve_gap}
        </p>
      )}
      {r.transactions.map((t) => (
        <p key={t.id}>
          <strong>{t.kind.replaceAll("_", " ")}</strong> · {t.id}
          <br />
          {t.postings.join(" · ")}
        </p>
      ))}
    </details>
  );
}

const size = 12;
export function Activity({
  load,
  revision,
  initial,
}: AnalysisProps & { initial: Result }) {
  const timeline = useRef<HTMLDetailsElement>(null);
  const [page, setPage] = useState<Page>();
  const [period, setPeriod] = useState("");
  const [category, setCategory] = useState("");
  const [offset, setOffset] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function read(start: number, month = period, kind = category) {
    setBusy(true);
    setError("");
    setPage(undefined);
    const query = new URLSearchParams({
      offset: String(start),
      limit: String(size),
      revision: String(revision),
    });
    if (month) query.set("period", month);
    if (kind) query.set("category", kind);
    try {
      const data = await load<Page>(`/timeline?${query}`);
      setPage(data);
      setCategories(data.categories);
      setOffset(start);
    } catch (e) {
      setError(
        e instanceof Error
          ? e.message
          : "Unable to verify the timeline. Reopen the session.",
      );
    } finally {
      setBusy(false);
    }
  }
  const [categories, setCategories] = useState<string[]>([]);
  return (
    <section className="cashflow" aria-label="Simulation history">
      <Health
        initial={initial}
        revision={revision}
        load={load}
        locked={busy}
        jump={(p) => {
          setPeriod(String(p));
          setCategory("");
          if (timeline.current) {
            timeline.current.open = true;
            timeline.current.querySelector("summary")?.focus();
          }
          void read(0, String(p), "");
        }}
      />
      <details
        id="life-decisions"
        tabIndex={-1}
        ref={timeline}
        onToggle={(e) => {
          if (e.currentTarget.open && !page && !busy && !error) void read(0);
        }}
      >
        <summary>Decision Timeline</summary>
        <p>
          Chronological activity. Monthly entries use the simulated closing
          boundary. Pending records preserve what was known then.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void read(0);
          }}
        >
          <fieldset disabled={busy} className="hub-actions">
            <legend>Filter history</legend>
            <label className="field">
              Period number
              <input
                className="control"
                type="number"
                min="0"
                max="1201"
                value={period}
                onChange={(e) => {
                  setPeriod(e.target.value);
                  setPage(undefined);
                }}
              />
            </label>
            <label className="field">
              Activity category
              <select
                className="control"
                value={category}
                onChange={(e) => {
                  setCategory(e.target.value);
                  setPage(undefined);
                }}
              >
                <option value="">All activities</option>
                {categories.map((c) => (
                  <option value={c} key={c}>
                    {c}
                  </option>
                ))}
              </select>
            </label>
            <Button type="submit">Show activity</Button>
          </fieldset>
        </form>
        {busy && <p role="status">Checking checkpoints and journal…</p>}
        {error && <p role="alert">{error} Use Show activity to retry.</p>}
        {page && (
          <>
            <p role="status">
              {page.engine} ·{" "}
              {page.total
                ? `Showing ${offset + 1}–${offset + page.items.length} of ${page.total}`
                : "No matching activity."}
            </p>
            {page.items.map((r) => (
              <Details item={r} key={r.id} />
            ))}
            <div className="hub-actions">
              {offset > 0 && (
                <Button variant="secondary" onClick={() => read(offset - size)}>
                  Previous activities
                </Button>
              )}
              {offset + size < page.total && (
                <Button onClick={() => read(offset + size)}>
                  Next activities
                </Button>
              )}
            </div>
          </>
        )}
      </details>
    </section>
  );
}
