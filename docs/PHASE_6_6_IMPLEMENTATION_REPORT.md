# Phase 6.6 · Portfolio valuation and return analytics

## Release scope

This report closes the combined review of [6.4](PHASE_6_4_IMPLEMENTATION_REPORT.md) at 6bbcdb3, [6.5](PHASE_6_5_IMPLEMENTATION_REPORT.md) at 5d40e31 and the 6.6 changes in this commit. Only new opt-in v8 life sessions can activate an empty virtual investment account. No change to independent stock practice, earlier simulation engines, saved profiles, existing forks, the active feature split or integrated-health-v1.

## Implementation and data

- Under backend/app, engines/valuation.py projects verified balances, claims, FIFO lots, flows and returns. engines/market_data.py shares publication and checksum checks with engines/execution.py. engines/overview.py includes marks in net worth. engines/timeline.py identifies instructions and labels household-only changes. engines/sip.py guards calendar overflow.
- services/simulations.py captures the relevant revisions during replay. services/investments.py, schemas/investments.py and api/simulations.py expose current marks and paged history under the existing ownership checks. [Formula, timing and API specification](PORTFOLIO_VALUATION_SPECIFICATION.md).
- Under frontend/src/features/workspace, portfolio.tsx and performance.tsx expose cash, exposure, holding details, lots, flows and checkpoint charts with exact figures. overview.tsx handles unavailable results. savings.tsx clarifies subtotals. workspace.css uses existing semantic styles.
- Evidence lives in backend/tests/test_valuation.py and frontend/e2e/profiles.spec.ts. README, tracker, architecture notes, simulation rules, schema notes and quality audit track use and limits.
- 0012_execution is the sole schema change across the three phases. It replaces two checks and adds a commodity guard without converting old books. SIP events use immutable commands. Valuations are read-only. There is no valuation cache or synthetic historical backfill.

## Reproduction and results

Use a disposable PostgreSQL 17 cluster and separate production frontend copies. Set the database and test URLs to the disposable instance. For browser tests use the same disposable Auth.js database, test-only local origins and fixture sessions. Never set test URLs to a working database.

- Python environment pip check passed. python -m unittest scripts.test_start_local passed three tests. python scripts/check_inventory.py matched all 114 IDs, 90 active (46/30/14), 24 retired.
- alembic -c backend/alembic.ini upgrade head, current and offline SQL generation reached 0012_execution. python scripts/audit_migrations.py observed 71 indexes and 172 constraints, preserved two guest runs, eight entries, one branch, one learning attempt, two practice books and two events, and restored the head.
- python -m pytest backend -q --tb=short passed 227 cases after publication checks were shared. Starlette warns about the test client's httpx dependency. Seven focused investment, SIP and valuation tests passed after typing the holding and lot contracts. Coverage includes stale and missing marks, historical cutoffs, cross-owner access, fee and income treatment, claims, reserved assets, multiple lots, redemption, cash reconciliation and zero denominators.
- In frontend, npm run lint, npm run typecheck, npm run format:check, npm test (10 tests) and npm run build (54 pages in each browser copy) passed.
- Browser verification uses npm run test:e2e -- --workers=1 --reporter=dot with Edge and Firefox. The first profile runs attempted navigation before the start command finished. The corrected test waits for the running revision and targets the action combobox. It exercises activation, funding, buying, SIP creation and processing, a chart, an accessibility scan and redemption. A focused Edge run passed.

## Combined verification and local rollout

Final backend regression passed all 227 cases after the typed contracts and timeline changes. Frontend checks also passed after aligning the overview types with nullable totals.

| Browser | Full run | Targeted rerun |
| --- | --- | --- |
| Edge | 42 passed, 2 profile timeouts | Both complete profiles passed after the checkpoint wait |
| Firefox | 41 passed, 2 profile timeouts and one dashboard heading timeout | All six cases in profiles.spec.ts and quality.spec.ts passed |

All 44 distinct cases per browser passed across the runs. This was not a single uninterrupted green run. Browser runs used the isolated API started before the final backend refinements. Final backend changes were exercised separately with PostgreSQL. Tests included both themes, 1440 and 320 pixel account journeys, keyboard, reduced motion and automated accessibility checks.

Local finlit advanced from 0011_investments to 0012_execution. Session, checkpoint, ledger transaction, investment account and investment entry counts were zero before and after. Populated history verification used disposable data only.

The Windows launcher rebuilt the local production frontend and connected to 0012_execution. Saved Simulations returned 200. Direct FastAPI and the Next proxy both reported the January 3, 2028 synthetic NAV with 18:00 effective and 21:00 publication times in IST. Both returned 401 for anonymous performance, portfolio and private observation queries. Temporary services, data and test copies were removed.

## Readiness and limits

Execution uses fictional prices with zero fees and immediate settlement. Late manual SIP processing uses the earlier due-date NAV and records the acquisition at confirmation. A date in the last partial period can be scheduled yet remain unprocessed if the session completes before manual confirmation. No automated monthly stage, delayed settlement, licensed data, bond or deposit execution, dividends, v8 branch cloning, advanced percentage methods or diversification scoring. History verifies the full journal even for a short response. No large-scale load claim, live Google or Resend test, or manual screen-reader certification. Browser tests use local fixture identities.

The next design review should settle monthly ordering, final-period processing and interactions with blocked decisions before enabling any automatic installments. Stop here for review.
