import type { Metadata } from "next";
import { ThemeSelect } from "@/components/ui/theme";
import { Status, EmptyState, Skeleton } from "@/components/ui/feedback";
import { Samples } from "./samples";

export const metadata: Metadata = { title: "Design system | FinLit Sandbox" };
const palette = ["950", "900", "800", "700", "600", "500", "300", "100", "50"];
export default function DesignSystem() {
  return (
    <main className="reference">
      <header className="reference-header">
        <div>
          <p className="reference-brand">FinLit Sandbox</p>
          <h1>Design system</h1>
        </div>
        <ThemeSelect />
      </header>
      <section className="spec-section">
        <div>
          <h2>Colour & type</h2>
          <p>Institutional navy and semantic foregrounds.</p>
        </div>
        <div className="spec-body">
          <section className="palette" aria-label="Navy scale">
            {palette.map((step) => (
              <div key={step}>
                <i style={{ background: `var(--color-navy-${step})` }} />
                <span>{step}</span>
              </div>
            ))}
          </section>
          <div className="status-row">
            <Status tone="positive">Positive</Status>
            <Status tone="negative">Negative</Status>
            <Status tone="warning">Warning</Status>
            <Status tone="information">Information</Status>
          </div>
        </div>
      </section>
      <Samples />
      <section className="spec-section">
        <div>
          <h2>Feedback</h2>
          <p>Loading and empty states.</p>
        </div>
        <div className="spec-body">
          <Skeleton label="Loading sample" />
          <EmptyState
            title="No observations"
            description="The selected sample has no recorded values."
          />
        </div>
      </section>
    </main>
  );
}
