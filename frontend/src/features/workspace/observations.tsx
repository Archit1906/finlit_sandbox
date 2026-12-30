import { useState } from "react";
import { Button } from "@/components/ui/button";
import { formatINR } from "@/lib/financial-display";
import type { AnalysisProps } from "./activity";

type Point = {
  effective: string;
  published: string;
  value: string;
  kind: string;
  terms: string | null;
};
type Series = {
  manifest: { version: string; source: string };
  cutoff: string;
  status: string;
  latest: Point | null;
  observations: Point[];
  gaps: string[];
};

function stamp(s: string) {
  return `${s.slice(0, 16).replace("T", " ")} IST`;
}

function Trend({ points }: { points: Point[] }) {
  // Only chart coordinates use approximate numbers. Amount labels use the original strings.
  const values = points.map((p) => Number(p.value));
  const low = Math.min(...values),
    high = Math.max(...values);
  const line = values
    .map(
      (v, i) =>
        `${4 + (i * 292) / (values.length - 1)},${high === low ? 40 : 75 - (70 * (v - low)) / (high - low)}`,
    )
    .join(" ");
  return (
    <figure className="market-trend">
      <figcaption>
        Published observations · {points[0].effective.slice(0, 10)} to{" "}
        {points[points.length - 1].effective.slice(0, 10)}
      </figcaption>
      <svg
        viewBox="0 0 300 80"
        role="img"
        aria-label={`Trend by observation, from ${formatINR(points[0].value)} to ${formatINR(points[points.length - 1].value)}. Exact values follow.`}
      >
        <polyline
          points={line}
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
        />
      </svg>
      <details>
        <summary>Observation history · INR</summary>
        <ol>
          {points.map((p) => (
            <li key={p.effective}>
              {stamp(p.effective)} · {formatINR(p.value)} · Published{" "}
              {stamp(p.published)}
            </li>
          ))}
        </ol>
      </details>
    </figure>
  );
}

export function Observations({
  instrument,
  revision,
  load,
}: AnalysisProps & { instrument: string }) {
  const [series, setSeries] = useState<Series>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function read() {
    setBusy(true);
    setError("");
    try {
      setSeries(
        await load<Series>(
          `/observations/${instrument}?revision=${revision}&days=30`,
        ),
      );
    } catch {
      setError(
        "Unable to verify market data. Retry or reopen the session if it changed.",
      );
    } finally {
      setBusy(false);
    }
  }
  const point = series?.latest;
  return (
    <div className="bill">
      {!series && !busy && (
        <Button variant="secondary" onClick={() => void read()}>
          {error ? "Retry observations" : "View synthetic data"}
        </Button>
      )}
      {busy && <p role="status">Checking publication times…</p>}
      {error && <p role="alert">{error}</p>}
      {series && (
        <>
          <p>
            Synthetic · {series.manifest.source} · {series.manifest.version} ·
            As of {stamp(series.cutoff)}
          </p>
          <p>Session status · {series.status}</p>
          {point ? (
            <>
              <strong>
                {point.kind === "offer" ? "Minimum deposit" : point.kind} ·{" "}
                {formatINR(point.value)}
              </strong>
              <p>
                Effective {stamp(point.effective)} · Published{" "}
                {stamp(point.published)}
              </p>
              {point.terms && <p>Illustrative terms · {point.terms}</p>}
            </>
          ) : (
            <p>No eligible observation available.</p>
          )}
          {series.gaps.length > 0 ? (
            <p>Missing data · {series.gaps.join(", ")}</p>
          ) : (
            point &&
            point.kind !== "offer" &&
            series.observations.length > 1 && (
              <Trend points={series.observations} />
            )
          )}
        </>
      )}
    </div>
  );
}
