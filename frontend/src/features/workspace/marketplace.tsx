import type { AnalysisProps } from "./activity";
import { Observations } from "./observations";
import { formatINR } from "@/lib/financial-display";
import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { query } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";

type Instrument = {
  id: string;
  symbol: string;
  version: string;
  name: string;
  category: string;
  subcategory: string;
  description: string;
  pricing: string;
  unit: string;
  increment: string;
  methods: string;
  minimum: string | null;
  risk: string;
  status: string;
  market_data: string;
  sector?: string;
  industry?: string;
  objective?: string;
  interest?: string;
  maturity?: string;
  face_value?: string;
  coupon?: string;
};
type Results = {
  items: Instrument[];
  categories: string[];
  total: number;
  version: string;
  mode: string;
  market_data: string;
  limit: number;
};

function Terms({ item: i }: { item: Instrument }) {
  const terms = {
    "Pricing convention": i.pricing,
    "Quantity step": `${i.increment} · ${i.unit}`,
    "Minimum amount": i.minimum
      ? formatINR(i.minimum)
      : "No fixed INR minimum specified",
    "Proposed methods": i.methods,
    "Educational risk": i.risk,
    Sector: i.sector,
    Industry: i.industry,
    Objective: i.objective,
    "Illustrative interest": i.interest,
    "Illustrative coupon": i.coupon,
    "Face value": i.face_value && formatINR(i.face_value),
    Maturity: i.maturity,
    "Historical market data": i.market_data,
    Revision: `${i.id} · ${i.version}`,
  };
  return (
    <dl className="instrument-terms">
      {Object.entries(terms).map(
        ([label, value]) =>
          value && (
            <div key={label}>
              <dt>{label}</dt>
              <dd>{value}</dd>
            </div>
          ),
      )}
    </dl>
  );
}

type Props = AnalysisProps & {
  pick?: (id: string, side: "buy" | "redeem") => void;
};
function Browse(props: Props) {
  const [category, setCategory] = useState("");
  const [phrase, setPhrase] = useState("");
  const [offset, setOffset] = useState(0);
  const [selected, select] = useState<Instrument[]>([]);
  const params = new URLSearchParams({
    q: phrase,
    offset: String(offset),
    limit: "6",
  });
  if (category) params.set("category", category);
  const { data, error, refetch } = useQuery(
    query<Results>(`catalogue?${params}`, { public: true }),
  );
  const [classes, setClasses] = useState<string[]>([]);
  const options = data?.categories ?? classes;
  return (
    <>
      <p>
        Fictional instruments · Synthetic catalogue · INR. Orders require an
        active compatible life account. Synthetic references are fictional, not
        forecasts. Deposits and bonds are browse-only. Risk labels describe each
        asset class’s main exposure and are not ratings.
      </p>
      <form
        className="instrument-filter"
        onSubmit={(e) => {
          e.preventDefault();
          setClasses(options);
          setOffset(0);
          setPhrase(
            String(new FormData(e.currentTarget).get("q") ?? "").trim(),
          );
        }}
      >
        <label className="field">
          Asset class
          <select
            className="control"
            value={category}
            onChange={(e) => {
              setClasses(options);
              setCategory(e.target.value);
              setOffset(0);
            }}
          >
            <option value="">All asset classes</option>
            {options.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
        <Field
          name="q"
          type="search"
          label="Symbol or instrument name"
          maxLength={80}
        />
        <Button type="submit">Search catalogue</Button>
      </form>
      {selected.length > 0 && (
        <section aria-label="Instrument comparison">
          <h4>Compare characteristics · {selected.length} of 2</h4>
          <div className="instrument-pair">
            {selected.map((i) => (
              <div key={i.id}>
                <strong>
                  {i.name} · {i.category}
                </strong>
                <Terms item={i} />
                <Button
                  variant="secondary"
                  onClick={() => select(selected.filter((s) => s.id !== i.id))}
                >
                  Remove {i.symbol}
                </Button>
              </div>
            ))}
          </div>
        </section>
      )}
      {error ? (
        <div role="alert">
          Catalogue unavailable. Check your connection.{" "}
          <Button onClick={() => void refetch()}>Retry catalogue</Button>
        </div>
      ) : !data ? (
        <p role="status">Loading instruments…</p>
      ) : (
        <>
          <p role="status">
            {data.total === 0
              ? "No matches. Change the asset class or search term."
              : `${data.total} ${data.total === 1 ? "instrument" : "instruments"}`}{" "}
            · {data.version} · Historical market data unavailable · Synthetic
            data in details
          </p>
          {data.items.map((i) => {
            const checked = selected.some((s) => s.id === i.id);
            return (
              <div className="instrument-row" key={i.id}>
                <details>
                  <summary>
                    <strong>
                      {i.symbol} · {i.name}
                    </strong>{" "}
                    · {i.category}
                  </summary>
                  <p>
                    {i.subcategory} ·{" "}
                    {["edu-004", "edu-005"].includes(i.id) || !props.pick
                      ? "Browse only"
                      : "Reference trading · account required"}
                  </p>
                  <p>{i.description}</p>
                  <Terms item={i} />
                  {props.pick &&
                    ["edu-001", "edu-002", "edu-003", "edu-006"].includes(
                      i.id,
                    ) && (
                      <div className="instrument-filter">
                        <Button onClick={() => props.pick?.(i.id, "buy")}>
                          Buy {i.symbol}
                        </Button>
                        <Button
                          variant="secondary"
                          onClick={() => props.pick?.(i.id, "redeem")}
                        >
                          Redeem {i.symbol}
                        </Button>
                      </div>
                    )}
                  <Observations {...props} instrument={i.id} />
                </details>
                <label>
                  <input
                    type="checkbox"
                    aria-label={`Compare ${i.symbol}`}
                    checked={checked}
                    disabled={!checked && selected.length === 2}
                    onChange={() =>
                      select(
                        checked
                          ? selected.filter((s) => s.id !== i.id)
                          : [...selected, i],
                      )
                    }
                  />{" "}
                  Compare
                </label>
              </div>
            );
          })}
          {offset > 0 && (
            <Button onClick={() => setOffset(offset - data.limit)}>
              Previous instruments
            </Button>
          )}
          {offset + data.limit < data.total && (
            <Button onClick={() => setOffset(offset + data.limit)}>
              Next instruments
            </Button>
          )}
        </>
      )}
    </>
  );
}

export function Marketplace(props: Props) {
  const [open, setOpen] = useState(false);
  return (
    <details
      className="cashflow"
      id="life-marketplace"
      tabIndex={-1}
      onToggle={(e) => setOpen(e.currentTarget.open)}
    >
      <summary>Investment marketplace</summary>
      {open && <Browse {...props} />}
    </details>
  );
}
