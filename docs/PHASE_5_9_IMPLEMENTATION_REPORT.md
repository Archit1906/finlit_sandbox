# Phase 5.9 financial health and decision evaluation

## Implementation

[Phase 5.8](PHASE_5_8_IMPLEMENTATION_REPORT.md) at b696e78 supplies the verified timeline. The new integrated-health-v1 evaluator uses the same locked replay for latest and historical results. [Scoring rules](SIMULATION_RULES.md) define weights, timing, denominators, rounding, evidence and missing-data handling. [Architecture](TECHNICAL_ARCHITECTURE.md) describes both authenticated endpoints and future evidence providers.

The existing workspace has a Financial Health panel with coverage, a paged bar chart, prior period details, change explanations and links into filtered activity. The timeline separates numerical facts from educational explanations. No prediction of avoided interest, hypothetical comparison, new branch, AI inference or credit rating. The original medical score and independent stock practice remain isolated.

## Numerical cases and verification

| Case | Result |
| --- | --- |
| Weighted components | 20 + 14 + 17 + 6 = 57 assessed points of 75. Result 76.00, Stable, 75% coverage. |
| No evidence | Null score and classification, 0% coverage. |
| Emergency choice | ₹45,000 bank unchanged, ₹50,000 emergency fell to ₹15,000 and net worth fell ₹35,000. |
| New loan | Bank and principal each rose ₹20,000. Net worth change ₹0.00. |
| Interrupted period | No score before confirmation. Retried resolution produced one close. The first recovery component earned 5.00, later 10.00 after rebuilding and a qualifying close. |
| Prior v7 | The session saved before Phase 5.8 retained its digest, detail and statement after both reads. Recovery evidence included the ₹35,000 gap. |

All financial checks used a disposable PostgreSQL 17 cluster and fictional identities. Schema head stayed at 0010_simulations. No permanent database migration was necessary.

- Baseline at 773185a passed 138 backend and 10 frontend tests. With FINLIT_TEST_DATABASE_URL set, `python -m pytest backend -q --tb=short` passed 164 tests with no skips and one existing Starlette TestClient deprecation warning. After enriching earlier bill payments without shifting timeline identities, the 26 tests in test_health.py and test_timeline.py passed again. Coverage includes concurrent requests, retry deduplication, tampered projections, altered checkpoints, invalid workspace, unauthorized users, versioned evidence, proration, inflation, caps, missed payments, catch-up and historical immutability.
- `python -m pip check`, `python -m unittest scripts.test_start_local` (3), Alembic current and offline upgrade, `python scripts/audit_migrations.py` and `python scripts/check_inventory.py` passed. Fresh schema inspection recorded 64 indexes and 149 constraints. Guest upgrade preserved existing records and the backup restored at head.
- Frontend npm lint, typecheck, format:check, 10 Vitest tests and Next production build passed. A first lint finding led to an explicit accessible name on each score bar.
- Playwright production runs used one worker, fictional authenticated sessions and the test-only slot 12 medical seed. Edge initially passed 42/44 and Firefox 41/44. Both exposed duplicate timeline panels after confirmation. The monthly and analysis components shared a React key. Distinct keys and a single-panel assertion fixed the issue. The two Edge account journeys passed on targeted rerun. The complete Firefox rerun passed 44/44, including the prior guest input focus failure, which did not reproduce. Coverage includes 1440 px light and 320 px dark, reduced motion, keyboard controls, axe and overflow checks, pending recovery, decision details, score evidence and links to activity.
- Reproduce the analytics cases with the README disposable test environment, running the test API with the simulation seed override used by test_events.dynamic for index 12, then `npm run test:e2e -- --workers=1 profiles.spec.ts`. Only the isolated test process used that override. Normal sessions retain their own saved seeds.

## Performance and readiness

On the seeded three-year scenario with scheduled reserves and a loan, measured via FastAPI TestClient and local PostgreSQL. Each request includes journal and checkpoint verification and returns up to 12 records.

| Completed periods | Timeline | Health history |
| ---: | ---: | ---: |
| 12 | 37.0 ms | 46.7 ms |
| 36 | 99.9 ms | 101.6 ms |

These are individual local measurements, not latency guarantees. The final response also carries structured per-component inputs. Full replay and cumulative event explanations grow with history. Maximum-length histories and sustained production traffic were not measured. Authentication used test sessions. External OAuth delivery and manual screen-reader testing were outside this verification.

The evidence is ready for Phase 5.10 design review. Retain session ownership, frozen inputs and engine-specific evidence boundaries. Coverage currently tops out at 75%. V1–2 and inherited branches have no complete supported series. No status promotions. All 90 active features retain the 46/30/14 split and all 24 retired identifiers are preserved. Work stops before Phase 5.10.
