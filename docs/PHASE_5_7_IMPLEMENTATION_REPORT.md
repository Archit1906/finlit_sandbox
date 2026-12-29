# Phase 5.7 dynamic events and recovery

## Scope

[Phase 5.6](PHASE_5_6_IMPLEMENTATION_REPORT.md) at 5dd7791 adds debt-v1. This change adds opt-in life-session-v7. A new saved simulation can run with or without dynamic events. No prior session changes version. No schema migration, account merge or historical rewrite. The active 90-feature list remains 46/30/14, with 24 retired IDs preserved separately.

## Implementation

- [Processing order and catalog](SIMULATION_RULES.md) pin one PCG64 draw, six essential shocks, a temporary income cut and a refund. Outcomes depend on the saved state. Preview, refresh and retries preserve the draw.
- [Architecture](TECHNICAL_ARCHITECTURE.md) covers the existing account API, pending state, authorization and continuation. Each command verifies the owned timeline, frozen inputs and journal before committing under the existing lock. The pending and resolution receipts have separate keys.
- The workspace shows the financial consequences of each valid source. Confirmation can release bank cash, emergency funds, general savings or a single goal, authorize a loan, or defer the cost without borrowing. Partial payments use the full available amount up to the charge. Multiple sources cannot be combined in one decision.
- Closed statements expose settlement history, shortfalls, loan repayments, the emergency balance gap and recovery status. The last closed statement remains historical while another period is pending. Recovery is measured at close.

## Acceptance evidence

| Case | Observed with fictional data |
| --- | --- |
| Emergency funds | Bank stayed at ₹45,000. Emergency cash fell from ₹50,000 to ₹15,000. Recovery required rebuilding and another qualifying close. |
| Partial payment | ₹8,000 against ₹20,000 left ₹12,000 outstanding and zero bank cash. Another ₹8,000 reduced the carried bill to ₹4,000. |
| Restart | One process saved an interrupted period with a housing expense. A fresh Python process authenticated to the same disposable database, compared the pending state and confirmed borrowing twice. Cursor increased by two entries total. Income ₹5,000, operating and event payments ₹15,600, interest ₹120. |
| History | A funded v5 fixture created before the debt changes retained its receipt and digest, then completed under savings-v1 without acquiring debt fields. |

## Verification

Used isolated PostgreSQL 17 and fictional accounts. No writes to working financial data. The pre-change baseline and cases 1–4 are recorded in the debt report.

- `python -m pytest backend -q --tb=short -s` with the test database enabled passed 138 tests in 194.85 seconds. No skips. Starlette warned about the TestClient HTTP dependency. Includes concurrent retries, rollback after simulated persistence failure, stale and invalid decisions, owner isolation, ledger integrity, prior engines, guest medical and independent practice.
- `python -m pip check`, `python -m unittest scripts.test_start_local` (3), Alembic current and offline upgrade SQL, `python scripts/audit_migrations.py` and `python scripts/check_inventory.py` passed. Fresh setup had 64 indexes and 149 constraints. Guest upgrade preserved life, branch, learning and practice records. Backup restored at 0010_simulations.
- Frontend npm lint, typecheck, format:check, 10 Vitest tests and production build (54 static pages) passed.
- Production Playwright with one worker on Edge and Firefox initially passed 42 of 44 per browser. Both account cases matched two elements with the same text. The corrected exact selector and pending reload check ran with a fixed medical draw on the isolated API. Both Edge cases passed. Firefox light passed, and dark passed on retry after allowing 30 seconds for a second tab reload. All 44 cases per browser have passing evidence across runs. The two corrected cases used the rebuilt production copy on port 3100, with Firefox selected via `--browser=firefox`. Coverage includes 1440 px light, 320 px dark, reduced motion, keyboard activation, overflow and axe scans.
- To force the crisis path on an isolated test API, use the same test-only seed override as `test_events.dynamic` with slot 12, then run `npm run test:e2e -- --workers=1 profiles.spec.ts` using the disposable identity database. Normal sessions use independent seeds.

## Performance and limits

The deterministic PostgreSQL TestClient run in test_three_year_decisions includes advances, decision submissions and verified reads. Cumulative elapsed time for 12 months with five decisions was 3.359 s and 36 months with 15 decisions took 18.162 s. During simultaneous browser runs the same counts took 6.832 s and 35.595 s. These are local measurements. Full replay and expanding recovery histories increase work with session length. The maximum 1,200 periods and sustained production load were not benchmarked.

Fictional probabilities and rates provide educational practice. A simulation can end with unpaid bills or debt. No external provider login, manual screen-reader review or live banking was exercised. No credit scoring, insurance, career engine, automated refinancing, or other excluded features.

## Phase 5.8 readiness

Decision IDs, choices, source postings, frozen inputs, cursor, random state and checkpoint history are available for design review. Before supporting rewind, define how to fork an unfinished event and benchmark large histories. Only existing generic branches are supported. Phase 5.8 has not started.
