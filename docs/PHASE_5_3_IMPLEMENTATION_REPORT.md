# Phase 5.3 baseline monthly cash flow

## Release decision

Ready for Phase 5.4 planning within the stated baseline. No Phase 5.4 work has begun. Monthly processing is available only for newly created authenticated v3 sessions. Start from an available saved profile to keep older runs intact. The guest medical exercise, independent stock practice and general profile wallets use their own books and controls.

Phase 5.2 commit [18bb6b2](https://github.com/Archit1906/finlit_sandbox/commit/18bb6b2ac5a1f979ed3cdf3e954843ab8a0fa358) introduced [period and income planning](PHASE_5_2_IMPLEMENTATION_REPORT.md). Both acceptance examples passed through the internal service before enabling public advancement. This release adds the settlement engine, versioned schemas, API, workspace, tests and operating documentation.

## Use and audit trail

1. Sign in and create a life session under Saved Simulations. Open income and recurring expense setup before starting. Income defaults to Other. Select salary, freelance, business or other for the single net amount.
2. Save individual bills or choose an existing item to edit or deactivate it. Up to 64 items can be configured per session. Amounts use nominal INR and the same input scale as profile amounts. The first request UUID identifies each bill. Revision metadata links to the immutable checkpoint timestamps. An additional charge needs explicit confirmation. Included items consume the corresponding baseline only while effective.
3. Prepare and start. Review next month before confirming Advance Month. Cancellation has no effect. A confirmed command closes just one anchored period, including a positive final partial period. After an uncertain response the client reads the latest server state. If this fails, reload and inspect the session before deciding whether to submit again.
4. Review the last statement, unpaid and skipped items and paginated history. Income and expense records include actual cash movements and stable posting references in the API. Recurring paid amounts are included in the two spending classes. Cumulative charges exclude repeated attempts at outstanding dues.

See [calculation rules](SIMULATION_RULES.md), [API and transaction sequence](TECHNICAL_ARCHITECTURE.md) and [storage](DATABASE_SCHEMA.md). No DDL, row rewrites or environment changes. V1 and v2 retain their historical semantics. The unmodified 0010_simulations schema stores the v3 snapshots. Recovery requires a v3-aware binary once a v3 save exists.

## Numerical evidence

| Opening | Income | Essential due | Discretionary due | Closing available | Unpaid | Skipped |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ₹1,00,000 | ₹50,000 | ₹25,000 | ₹10,000 | ₹1,15,000 | ₹0 | ₹0 |
| ₹0 | ₹10,000 | ₹15,000 | ₹5,000 | ₹0 | ₹5,000 | ₹5,000 |

A separate fresh-process check created both sessions with zero debt on disposable PostgreSQL, then logged in again from another Python process. Repeating each request returned the same receipt, one history row and the same digest. No second posting occurred. Another test covered ₹500 of carried essentials, a fixed ₹400 allocation, an indexed ₹200 allocation and a ₹400 residual. Period two paid ₹1,501.96 essential and ₹10.03 discretionary from ₹2,000, leaving ₹488.01.

## Verification

Commands run from the repository root with test settings and disposable PostgreSQL 17, or inside isolated frontend copies with the identity test fixture and test API. No working database was used for test writes.

| Check | Result |
| --- | --- |
| backend/.venv/Scripts/python -m pytest backend -q --tb=short -s | 108 passed, zero skipped. One existing Starlette TestClient deprecation warning |
| python -m pip check and python -m unittest scripts.test_start_local using the backend environment | No broken requirements and 3 launcher tests passed |
| alembic -c backend/alembic.ini upgrade head, current, upgrade head --sql and python scripts/audit_migrations.py | Head 0010_simulations. Fresh creation, guest upgrade, repeat upgrade, failure rollback and restore verified. 16 guest rows, 64 indexes and 149 constraints |
| npm.cmd run typecheck, lint, format:check and npm.cmd test | Passed, 117 linted files and 10 tests |
| npm.cmd run build and npm.cmd run test:e2e -- --workers=1 --reporter=dot | Production builds passed. Edge 44 passed in 3.5 minutes and Firefox 44 passed in 4.0 minutes. Zero skips |
| backend/.venv/Scripts/python scripts/check_inventory.py | 90 unique retained IDs across 12 modules, 46/30/14 and all 24 retired IDs preserved |

One expanded test run had 107 passes and a fixture failure. Assigning ₹1 to an opening ₹1 projection did not cause drift. The test now adds ₹1 and verifies rejection. No production code change was needed. The final suite passed.

The PostgreSQL suite covers authorization, workspace markers, stale commands, exact retries, conflicting keys, concurrent advancement, rollback after postings, projection and statement drift, frozen assumptions, held funds, decision gates, branch history, settlement, inactive and expired bills, classification, zero values, partial periods, historical versions and completion. Browser coverage includes cancellation, confirmed advancement, refresh, history, recurring setup, keyboard operation, reduced motion, 320px dark and 1440px light checks with axe, guest medical runs and stock practice.

## Performance and limitations

The three-year test runs 36 sequential API writes on a 1,096-day profile with two baseline expense classes and sufficient cash. A focused local run took 0.221 s through month 12 and 0.975 s through month 36. Under concurrent build and browser load, one run took 1.383 s and 4.341 s respectively. These are cumulative local timings without preview or rendering. They are not production latency targets.

One advance replays the locked journal once, compares reconstructed commands with committed postings and applies new commands to the verified state. Detail, preview and each history page verify the prefix again. Cost grows with timeline length. Long-lived arrears increase checkpoint size. No 100-year load test or production traffic benchmark was performed. Profile income is a single nominal flow. The schedule freezes at start and does not support intra-month billing. No automated debt, tax, savings, budget, events or investment processing. Unpaid essentials remain separate from opening debt. External provider sign-in, manual screen-reader and physical-device checks were outside these tests.

No complete product feature was promoted to Tested. Revisit long-history performance and review future financial rules before expanding the model.
