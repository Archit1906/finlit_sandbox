# Proposed source evaluation

No provider selected or contacted. These are questions for a later licensed-data review. A public download alone does not establish redistribution rights.

| Candidate source class | Required coverage and timings | Corrections and actions | Suitability gate |
|---|---|---|---|
| Venue archives or licensed equity and ETF feed | Listings including delistings, sessions, halts, timezone and publication of close | Splits, mergers, dividends and original versus restated bars | Require unadjusted observations and dated action files |
| Fund administrator NAV releases | Scheme and class identifiers, holidays, NAV date, cutoff and actual release time | Restated NAV, scheme mergers and distributions | Exclude same-day NAV until published |
| Deposit term archive | Effective offer windows, tenor, compounding and maturity conventions | Preserve original contracted rate through later changes | Require reproducible offer vintages and terms |
| Bond terms and market archive | Instrument, coupon schedule, day count, maturity and dated executable or reference quotes | Calls, defaults, accrued interest and clean versus dirty price | Reject ambiguous conventions or missing liquidity evidence |
| Gold reference publisher | Grade, currency, unit, fixing calendar and release time | Revised fixings and unit conversions | Require a documented mapping to the fictional product |

For each candidate request a sample manifest with source owner, license identifier, permitted storage, display, educational redistribution, derived data and post-termination replay rights, fees, retention, outage policy and backfill schedule. Record acquisition time, effective and publication instants, timezone, immutable vintage, content checksum, schema and correction lineage. Reject unlicensed uses, survivorship-only universes, ambiguous timestamps and incomplete windows. Rehearse weekends, gaps, late publications and corrected values against a frozen earlier as-of query before accepting a source. Availability and price remain unknown.
