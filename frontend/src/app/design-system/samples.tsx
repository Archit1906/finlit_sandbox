"use client";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Field } from "@/components/ui/field";
import { ConfirmDialog } from "@/components/ui/confirm-dialog";
import { DataTable } from "@/components/ui/data-table";
import { CurrencyValue, PercentageChange } from "@/components/financial/values";
import { ChartFigure } from "@/components/charts/chart-figure";
const observations = [
  { period: "January", amount: "124850.00", change: "1.24" },
  { period: "February", amount: "123970.50", change: "-0.70" },
  { period: "March", amount: "123970.50", change: "0.00" },
];
const series = [
  { label: "Original", value: 6 },
  { label: "Alternative", value: 8 },
];
export function Samples() {
  const [name, setName] = useState("Baseline");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  return (
    <>
      <section className="spec-section">
        <div>
          <h2>Inputs & actions</h2>
          <p>Labels, validation and confirmation.</p>
        </div>
        <div className="spec-body">
          <form
            noValidate
            onSubmit={(event) => {
              event.preventDefault();
              if (!name.trim()) {
                setError("Enter a sample name.");
                setMessage("");
                event.currentTarget.querySelector("input")?.focus();
                return;
              }
              setError("");
              setMessage(`Sample saved: ${name.trim()}`);
            }}
          >
            <Field
              required
              label="Sample name"
              hint="Used only in this preview."
              value={name}
              error={error}
              onChange={(event) => {
                setName(event.target.value);
                setError("");
                setMessage("");
              }}
            />
            <div className="actions">
              <Button type="submit">Save sample</Button>
              <ConfirmDialog
                trigger="Reset sample"
                title="Reset sample?"
                description="Restore the name to Baseline."
                confirmLabel="Reset name"
                onConfirm={() => {
                  setName("Baseline");
                  setMessage("Sample reset.");
                  setError("");
                }}
              />
            </div>
          </form>
          <div role="status">{message}</div>
        </div>
      </section>
      <section className="spec-section">
        <div>
          <h2>Financial data</h2>
          <p>Indian currency grouping and signed changes.</p>
        </div>
        <div className="spec-body">
          <DataTable
            caption="Illustrative values"
            rows={observations}
            rowKey={(r) => r.period}
            columns={[
              { key: "period", heading: "Month", render: (r) => r.period },
              {
                key: "amount",
                heading: "Amount (INR)",
                numeric: true,
                render: (r) => <CurrencyValue amount={r.amount} />,
              },
              {
                key: "change",
                heading: "Change",
                numeric: true,
                render: (r) => <PercentageChange percent={r.change} />,
              },
            ]}
          />
        </div>
      </section>
      <section className="spec-section">
        <div>
          <h2>Chart presentation</h2>
          <p>Series labels, provenance and tabular access.</p>
        </div>
        <div className="spec-body">
          <ChartFigure
            title="Timeline comparison"
            summary="The alternative sample spans two more months."
            source="Source · Illustrative data"
            plot={
              <div className="bar-plot">
                {series.map((r) => (
                  <div key={r.label}>
                    <span>{r.label}</span>
                    <i style={{ width: `${r.value * 10}%` }} />
                    <b>{r.value} mo</b>
                  </div>
                ))}
              </div>
            }
            table={
              <DataTable
                compact
                caption="Sample duration"
                rows={series}
                rowKey={(r) => r.label}
                columns={[
                  { key: "series", heading: "Series", render: (r) => r.label },
                  {
                    key: "months",
                    heading: "Months",
                    numeric: true,
                    render: (r) => r.value,
                  },
                ]}
              />
            }
          />
        </div>
      </section>
    </>
  );
}
