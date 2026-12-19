import Link from "next/link";
import { DataTable } from "@/components/ui/data-table";
import { CurrencyValue as Money } from "@/components/financial/values";
import { Review } from "@/features/public/review";
import { AllocationChart, EventList, PanelLink } from "./dashboard";
import type { Context, Summary } from "./plan";

const installments = [
  {
    date: "05 Jul 2026",
    principal: "10000",
    interest: "300",
    balance: "20000",
  },
  {
    date: "05 Aug 2026",
    principal: "10000",
    interest: "200",
    balance: "10000",
  },
  { date: "05 Sep 2026", principal: "10000", interest: "100", balance: "0" },
];
export function Details({
  section,
  context,
  summary,
}: {
  section: string;
  context: Context;
  summary: Summary;
}) {
  const demo = context.id === "example";
  if (section === "profile")
    return (
      <section className="panel detail-panel">
        <h2>Starting profile</h2>
        <Review setup={context.setup} preferences={context.current?.setup} />
        <p>
          Original setup values are shown here. The saved budget and goals can
          be edited separately.
        </p>
        <div className="actions">
          <Link href="/register">Create another profile</Link>
          <Link href="/login">Manage guest profiles</Link>
        </div>
      </section>
    );
  if (section === "markets/portfolio")
    return (
      <section className="panel detail-panel">
        <h2>Integrated assets</h2>
        <p>
          Includes cash and investments in this life profile. Independent
          practice accounts are excluded.
        </p>
        <AllocationChart summary={summary} />
        <p>
          Investments total <Money amount={summary.investments} />
        </p>
        {!demo && (
          <p>
            Integrated execution is unavailable. Only virtual account balances
            are shown.
          </p>
        )}
      </section>
    );
  if (section === "events")
    return (
      <section className="panel detail-panel">
        <h2>Upcoming obligations</h2>
        <EventList example={demo} />
        <div className="actions">
          <PanelLink href="/debt">Debt schedule</PanelLink>
          <PanelLink href="/insurance">Policy details</PanelLink>
        </div>
      </section>
    );
  if (section === "insurance")
    return (
      <section className="panel detail-panel">
        <h2>Health insurance</h2>
        {demo ? (
          <>
            <p>Illustrative policy · Monthly premium ₹1,200 due 12 Jul 2026</p>
            <dl className="finance-list">
              <div>
                <dt>Hospitalisation cover</dt>
                <dd>₹5,00,000</dd>
              </div>
              <div>
                <dt>Exclusions</dt>
                <dd>
                  Routine outpatient visits and elective cosmetic procedures
                </dd>
              </div>
              <div>
                <dt>Claims</dt>
                <dd>No claims filed</dd>
              </div>
            </dl>
          </>
        ) : (
          <p>No policy or claim information was supplied with this profile.</p>
        )}
        <PanelLink href="/budget">Plan monthly expenses</PanelLink>
      </section>
    );
  return (
    <section className="panel detail-panel">
      <h2>Outstanding principal</h2>
      <p>
        <Money amount={summary.debt} />
      </p>
      {demo ? (
        <>
          <p>
            Illustrative loan · 12% APR · 3 months remaining · Next payment
            ₹10,300 on 05 Jul 2026
          </p>
          <p>
            This sample schedule uses equal principal payments and monthly
            interest of 1% on opening principal. No fees are included.
          </p>
          <DataTable
            caption="Remaining amortization schedule"
            rows={installments}
            rowKey={(row) => row.date}
            columns={[
              { key: "due", heading: "Due", render: (r) => r.date },
              {
                key: "principal",
                heading: "Principal",
                numeric: true,
                render: (r) => <Money amount={r.principal} />,
              },
              {
                key: "interest",
                heading: "Interest",
                numeric: true,
                render: (r) => <Money amount={r.interest} />,
              },
              {
                key: "balance",
                heading: "Balance",
                numeric: true,
                render: (r) => <Money amount={r.balance} />,
              },
            ]}
          />
        </>
      ) : (
        <p>
          The opening profile contains a debt total only. Interest, term and
          scheduled payments require loan terms.
        </p>
      )}
      <PanelLink href="/budget">Review monthly budget</PanelLink>
    </section>
  );
}
