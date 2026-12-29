import { useState } from "react";
import { Button } from "@/components/ui/button";
import type { AnalysisProps } from "./activity";

type Close = {
  period: number;
  closing: string;
  revision: number;
  cursor: number;
  version: string;
  score: string | null;
  earned: string;
  classification: string | null;
  limited: boolean;
  coverage: number;
  missing: string[];
  components: {
    name: string;
    points: string | null;
    weight: number;
    basis: string;
  }[];
  changes: string[];
  warnings: string[];
};
export type Result = {
  latest: Close | null;
  items: Close[];
  reason: string | null;
  more?: boolean;
};
type Jump = { jump: (period: number) => void; locked: boolean };

function Evidence({ row: r, jump, locked }: Jump & { row: Close }) {
  return (
    <>
      <dl className="clock-facts">
        <div>
          <dt>Financial Health Score</dt>
          <dd>{r.score === null ? "Unavailable" : `${r.score} / 100`}</dd>
        </div>
        <div>
          <dt>Educational classification</dt>
          <dd>{r.classification ?? "Unavailable"}</dd>
        </div>
        <div>
          <dt>Assessment coverage</dt>
          <dd>
            {r.coverage}% {r.limited && "· Limited"}
          </dd>
        </div>
      </dl>
      <p>
        Period {r.period} · Closed {r.closing} · Revision {r.revision} · Ledger
        cursor {r.cursor} · {r.version}
      </p>
      {r.score !== null && (
        <p>
          Earned {r.earned} ÷ assessed {r.coverage} × 100. Displayed points are
          rounded. The score uses full precision.
        </p>
      )}
      <h4>Component evidence</h4>
      {r.components.map((c) => (
        <details key={c.name} className="bill">
          <summary>
            {c.name} · {c.points ?? "Unassessed"} / {c.weight}
          </summary>
          <p>{c.basis}</p>
        </details>
      ))}
      <h4>What changed</h4>
      {r.changes.map((change) => (
        <p key={change}>{change}</p>
      ))}
      {Array.from(new Set(r.warnings)).map((w) => (
        <p className="bill" key={w}>
          <strong>Practice warning</strong> · {w}
        </p>
      ))}
      <Button
        disabled={locked}
        variant="secondary"
        onClick={() => jump(r.period)}
      >
        View period {r.period} activity
      </Button>
    </>
  );
}

export function Health({
  revision,
  load,
  jump,
  locked,
  initial,
}: AnalysisProps & Jump & { initial: Result }) {
  const [data, setData] = useState<Result>(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function read(before?: number) {
    setBusy(true);
    setError("");
    try {
      const next = await load<Result>(
        `/health?revision=${revision}${before ? `&before=${before}` : ""}`,
      );
      setData(next);
    } catch (e) {
      setError(
        e instanceof Error ? e.message : "Could not verify this series.",
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <details
      id="life-health"
      tabIndex={-1}
      onToggle={(e) => {
        if (e.currentTarget.open && !data && !busy && !error) void read();
      }}
    >
      <summary>Financial Health</summary>
      <p>
        Educational simulation indicator only. This is not a credit rating. Only
        reconciled periods count. A pending decision leaves the previous score
        in place.
      </p>
      {busy && <p role="status">Verifying closed periods…</p>}
      {error && (
        <>
          <p role="alert">{error}</p>
          <Button onClick={() => read()}>Retry health history</Button>
        </>
      )}
      {data?.reason && <p role="status">{data.reason}</p>}
      {data?.latest && (
        <>
          <h3>Latest closed period</h3>
          <Evidence row={data.latest} jump={jump} locked={locked} />
          <h4>Score history</h4>
          <p>
            Compare only matching components and model versions. Each bar shows
            a score out of 100.
          </p>
          <figure className="score-bars">
            <figcaption>Closed periods · oldest first on this page</figcaption>
            {data.items
              .slice()
              .reverse()
              .map((r) => (
                <div key={r.period}>
                  <div className="clock-progress">
                    Period {r.period} · {r.score ?? "Unavailable"} ·{" "}
                    {r.coverage}% coverage
                    {r.score !== null && (
                      <progress
                        aria-label={`Period ${r.period} health score`}
                        max="100"
                        value={r.score}
                      />
                    )}
                  </div>
                  <p>
                    {r.version} · Unassessed {r.missing.join(", ")}
                  </p>
                  {r.period !== data.latest?.period && (
                    <details>
                      <summary>Period {r.period} evidence</summary>
                      <Evidence row={r} jump={jump} locked={locked} />
                    </details>
                  )}
                </div>
              ))}
          </figure>
          <div className="hub-actions">
            {data.more && (
              <Button
                disabled={busy}
                onClick={() => read(data.items.at(-1)?.period)}
              >
                Earlier scores
              </Button>
            )}
            {data.items[0]?.period !== data.latest.period && (
              <Button
                disabled={busy}
                variant="secondary"
                onClick={() => read()}
              >
                Latest scores
              </Button>
            )}
          </div>
        </>
      )}
    </details>
  );
}
