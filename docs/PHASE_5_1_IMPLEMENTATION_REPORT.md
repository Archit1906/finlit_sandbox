# Phase 5.1 implementation report

## Release decision

The local clock foundation is ready for Phase 5.2 planning. Monthly financial processing is intentionally unavailable. No elapsed real time, navigation, pause, resume or repeated request can move a financial period. No new public command, environment variable or database migration was introduced.

[Baseline at 15f87a4](PHASE_5_BASELINE_AUDIT.md) · [Active roadmap](IMPLEMENTATION_STATUS.md#product-inventory) · [Rules](SIMULATION_RULES.md) · [Processing order](TECHNICAL_ARCHITECTURE.md) · [Storage](DATABASE_SCHEMA.md)

## Implementation

- backend/app/engines/clock.py provides deterministic Gregorian boundaries, completed and remaining periods, progress, a pinned annual-to-monthly conversion and an internal read-only MonthPlan. No forecast, cash flow, valuation or random draw is executed.
- backend/app/engines/simulations.py, schemas/simulations.py and services/simulations.py distinguish v1 and v2. Replay validates the snapshot shape and canonical values against the frozen inputs, lifecycle commands and verified ledger. An incomplete v2 timeline cannot be completed through the internal lifecycle event. Conflicting receipts, stale revisions and unsupported versions fail closed.
- The existing Saved Simulations account detail shows the verified dates, period counts, progress, lifecycle state, assumed annual inflation and ledger revision. The UI uses native progress semantics and responsive V2.0 styles. Older saves show their actual dates and a lifecycle-only explanation. The separate seven-day guest exercise retains its own controls.
- The approved roadmap applies to 90 unique IDs across 12 modules. P0 has 46, P1 has 30 and P2 has 14. The original source, retired rows and implementation statuses are preserved. Features 2.1 and 2.7 remain In progress. Features 2.2 and 2.6 remain Planned because the clock and conversion contract alone do not deliver the full financial engines.

## Migration and compatibility evidence

Head 0010_simulations already stores immutable JSONB versions and snapshots. No DDL, re-seeding or production data migration is necessary. A disposable PostgreSQL 17 instance was populated before implementation with the original a8f570e session, profile and wallet fixtures. After implementation an independently authenticated test client fetched the same profile, wallet and paused revision 3, including the original digest. Resume succeeded and through=3 reproduced the exact earlier detail. The wallet remained unchanged.

A new session has a separate book opened from the saved profile version's savings and debt. Frozen inputs and ledger evidence stay independent of a general wallet, branch, medical run or stock book. Forks inherit the timeline version. A failed premature completion was tested with a reservation release in the same transaction. The rollback preserved the reservation, checkpoint and original branch.

## Test evidence

Use the README environment and a disposable PostgreSQL database. The isolated builds used fictional credentials, synthetic sessions and a browser-bound test challenge. No external email or OAuth user was used.

| Checks | Observations |
| --- | --- |
| python -m pytest backend -q -ra --tb=short | 87 passed, zero skipped. One existing Starlette TestClient deprecation warning |
| python -m pip check and python -m unittest scripts.test_start_local | Dependencies consistent, three launcher tests passed |
| python -m alembic -c backend/alembic.ini upgrade head, current and upgrade head --sql | Fresh initialization, current revision and offline script generation passed |
| python scripts/audit_migrations.py | Upgrade, injected failure rollback, repeated upgrade and restore preserved 16 guest rows. Schema matched 64 indexes and 149 constraints |
| python scripts/check_inventory.py | 90 active and 24 archived IDs matched the source. Exact priority mapping checked |
| npm.cmd --prefix frontend run typecheck, lint, format:check and test | Passed, 116 files linted and 10 unit tests |
| npm.cmd run build and npm.cmd run test:e2e -- --workers=1 --reporter=dot | Isolated Next.js builds passed. Edge 44 passed and Firefox 44 passed, zero skipped in both runs. |
| Additional calendar sweep | 12,936 windows passed across nine years including 1900, 2000, 2100 and 2400. Checked first and last boundaries, clamping and completion for 22 durations through 36,500 days |

backend/tests/test_clock.py covers day ranges, end overflow, anchoring, leap days, short final periods, year rollover, deterministic inflation precision, state and revision gates, public advance rejection, tampering and historical compatibility. backend/tests/test_simulations.py covers v1 and v2 branches, concurrency, duplicate commands and rollback. frontend/e2e/profiles.spec.ts checks 29 February 2028, the 29 March next boundary, the 29 May exclusive end, three periods, zero progress after resume and the 4.00% disclosure. Browser regression coverage includes the medical exercise, stock practice, navigation, keyboard, automated accessibility, responsive views and both themes.

The Windows launcher rebuilt and restarted both local services against schema 0010_simulations. Health, Saved Simulations and Dashboard returned 200. The account simulations endpoint returned 401 without a session. OpenAPI exposed the new clock fields.

## Open decisions and limits

Before any future processing, approve partial-period income and expense treatment, bill timing, shortfall precedence, contribution cutoffs and applicable inflation categories. The fictional 4.00% assumption is pinned for educational use only. No production identity-provider round trip, manual screen-reader audit, physical-device handoff or multi-year processing load test was performed. A prior v1-only binary cannot open v2 timelines. Preserve all versions during rollback. Phase 5.2 requires separate authorization.
