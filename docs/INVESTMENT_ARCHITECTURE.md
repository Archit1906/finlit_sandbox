# Integrated investment architecture

## Phase 6 closeout

[Final findings and measurements](PHASE_6_FINAL_AUDIT.md). History remains authoritative. The monthly transaction verifies its newly appended investment suffix before persisting the checkpoint.

## Phases 6.7 and 6.8

[Automatic close](MONTHLY_INVESTMENT_INTEGRATION_SPECIFICATION.md) extends v8 by opt-in versioning only. [Dashboard](INVESTMENT_DASHBOARD_SPECIFICATION.md) includes both manual and automatic books.

## Phase 6.6 marks

[Valuation and future return interfaces](PORTFOLIO_VALUATION_SPECIFICATION.md) reconcile the activated account by checkpoint. Verified holdings, claims and free and reserved cash feed life net worth once. Practice accounts remain excluded.

## Phase 6.4 activation

[Execution v1](INVESTMENT_EXECUTION_SPECIFICATION.md) supersedes fixture-only limits solely for newly opted-in v8 accounts.

## Phase 6.3 implementation

[Approved FIFO and fixture contracts](INVESTMENT_ACCOUNTING_SPECIFICATION.md) implement the accounting foundation. The service validates account ownership and ledger references. The test projection is separate from live posting rights. The earlier design below describes future integration where it goes beyond this boundary.

## Phase 6.2 implementation

[Market data v1](MARKET_DATA_ENGINE_SPECIFICATION.md) supplies read-only synthetic references independently of the frozen catalogue and practice quotes. The historical provider is available only through validated internal imports. No trading, funding or valuation rights follow from a reference.

## Current boundary

The Phase 6.1 service publishes fictional INR instrument characteristics. Its immutable seed, validation and read endpoints have no account inputs. A selected life session hosts the panel. The catalogue is public, identical across owners, and never part of checkpoint state. No market observation, financial action or portfolio exists through this interface. Keep future components in the existing FastAPI application.

## Ownership and version contracts for later approval

Resolve (owner UUID, workspace, simulation UUID, timeline, book UUID) from authenticated access and the verified simulation header. Validate branch ancestry and lifecycle, then lock that book and verify the expected revision, digest and cursor. The investment cash subaccount and positions must belong to that same book. No implicit funding. No profile wallet, medical journal, independent stock account or parent timeline is an eligible source. Forks must have their own state pinned to the fork cursor.

Persist an immutable policy bundle per future compatible engine. Every order, fill, income event, position change and mark references the bundle plus stable instrument ID, symbol, catalogue version, observation IDs and ledger links. The bundle pins engine, investment rules, catalogue digest, quantity policy, mode, dataset vintage, generator or provider, calendar, pricing, settlement, fee, basis, corporate action and valuation versions. Reject unknown combinations. Never resolve historical data via a latest alias. v1–v7 have no execution capability. A new catalogue release must retain the previous release and preserve symbol-to-ID mappings. Visibility is separate from revision identity. Metadata discovery is independent of session date and implies no trading eligibility.

| Component | Future inputs and output | Required checks |
|---|---|---|
| Ingestion | Authorized source manifest and raw bytes → immutable vintage, normalized observations, checksums | License, identity mapping, corrections and complete coverage |
| Synthetic generator | Version, seed, stream index, instrument and simulated tick → labelled observation | Independent random stream, deterministic replay, no wall clock |
| Calendar and pricing | Pinned session times, venue, holidays, fund cutoffs, valuation clock → eligible price reference | No future publication, unsupported range or silent carry |
| Accounts and execution | Explicit instruction, available investment cash or units, eligible price → reservation and fill legs | Same book, available funds, increments and price precision |
| Settlement | Fill, calendar, rule → pending then eligible proceeds and units | No spending pending proceeds, one release per hold |
| Positions and basis | Confirmed fills and fees → units, carrying cost and realized changes | Reconcile by commodity and cursor. Evaluate weighted average versus lots before approval |
| SIP scheduler | Confirmed mandate, due date and calendar → unique due occurrence | No reruns, implicit credit or invented NAV |
| Income | Eligible entitlement, record date, payment terms → separate distribution or interest posting | Prove ownership at cutoff, deduplicate entitlement |
| Reporting | Settled and pending positions, eligible marks and liabilities → dated reconciliation | Show missing valuations explicitly. Do not double-count pending assets |

## Ledger integration

Keep ledger-inr-v1 and its quote registry frozen. A future resolver must use (commodity namespace, instrument ID, catalogue revision, unit policy) instead of extending the practice symbol map. Parse bounded decimal strings, reject excess precision and nonmultiples before arithmetic. INR remains half-even paise. Proposed metadata uses whole shares and ETF units, 0.001 fund units and grams, single bond denominations and single deposit contracts. Principal is INR. Unit metadata grants no posting rights. Approve price scale, accrual, rounding residuals, settlement dates, fees and basis rules before activating any new commodity.

A single PostgreSQL transaction owns receipt, postings, position changes and checkpoint. Check the request fingerprint on idempotent retries and reject conflicting keys. Funding transfers available bank cash to investment cash within the book. Reserve cash or units before execution. Balance each commodity independently against venue or clearing accounts. A purchase exchanges cash for units without a living expense. A sale releases units against a settlement claim. Settlement converts the claim into available cash once. Recognize fees explicitly and distinguish realized disposal results from valuation changes. Separate salary, distributions and interest. Marking changes valuation only. Reconcile available plus reserved units, ledger cursor, carrying values and liabilities before reporting. Reverse by reference on correction.

Future health evidence requires the verified owner, session, book, period, closing cursor, valuation policy, dataset and coverage plus a reconciled exposure breakdown. Missing evidence stays unassessed. No change to integrated-health-v1.

## Hybrid data controls

A historical request must specify requested window, venue timezone, calendar, as-of instant and dataset vintage. Reject gaps or dates outside coverage, including sessions outside the dataset. Require effective time and first publication of each observation or correction at or before the decision instant. Select only the latest eligible revision from the pinned vintage. Require point-in-time universe membership and corporate actions. Never backfill from a future quote, another asset or synthetic stream. Synthetic runs use only their pinned generator. A mode switch would require an explicitly versioned new timeline. See [source evaluation](MARKET_DATA_SOURCE_EVALUATION.md).
