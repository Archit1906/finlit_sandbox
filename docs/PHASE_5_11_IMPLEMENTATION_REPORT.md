# Phase 5.11 implementation report

The local integration review starts from dashboard commit 043423d on baseline 1935906. See the [final audit](PHASE_5_FINAL_AUDIT.md), [90-feature evidence register](PHASE_5_FEATURE_AUDIT.md) and [dashboard implementation](PHASE_5_10_IMPLEMENTATION_REPORT.md). No additional schema, new engine version or priority change.

## Repeatable journeys

- backend/tests/test_overview.py exercises synthetic authenticated owners, saved profile, isolated book, recurring costs, budget allocation, emergency and goal schedules, loan, card and purchase. Run test_complete_journey with both event settings crossed with ₹100,000 opening and ₹50,000 income or zero opening and ₹100 income. Compare previews to immutable state. Reject a bad cursor. Race identical advances, reopen a pending decision in a fresh client and race duplicate confirmations. Pause, sign back in, resume, finish and compare receipts, activity, recovery, health, final debt and postings. The test-only inspection route checks every journal sum and nonnegative cash accounts across all checkpoints.
- frontend/e2e/profiles.spec.ts extends the real browser workspace journey in both themes. It exercises a loan, scheduled servicing and a ₹1,000 credit purchase. Discard a successful advance response and require verified recovery after one write. Refresh with the final response deliberately held after server commit, reopen revision 15 and check the final summary. Inspect the separate events session, score, backing timeline, session switch and history navigation. The conditional crisis path depends on the generated event. The API suite forces the mandatory decision deterministically.
- An additional disposable process test saved a housing decision, recreated FastAPI in a separate Python process on the same cluster, compared the entire overview, then submitted the same resolution twice. Only two journal commands were added for resolution. Earned income ₹5,000, expenses paid ₹15,600 and interest accrued ₹120. This was a local experiment, separate from pytest.

## Verification log

Use the README test setup with a disposable PostgreSQL 17 cluster, synthetic Auth.js fixtures and the backend virtual environment. Never point test or migration rehearsal settings at the working database.

| Command or check | Outcome |
|---|---|
| python -m pytest backend -q --tb=short | 173 passed in 87.80 s including PostgreSQL. Baseline 164. Starlette TestClient deprecation warning |
| python -m unittest scripts.test_start_local | 3 passed |
| python -m pip check | Passed |
| uvx pip-audit --no-deps --disable-pip -r backend/requirements.txt --progress-spinner off | One Pillow advisory, see final audit |
| alembic -c backend/alembic.ini current and upgrade head --sql | 0010_simulations and SQL generation passed |
| python scripts/audit_migrations.py | Fresh, failed upgrade rollback, retry, repeat, dump and restore passed |
| python scripts/check_inventory.py | 12 modules, 46/30/14, 24 retired. Compared all nine-column register rows to tracker and checked referenced implementation and test paths |
| npm run lint, npm run typecheck, npm run format:check, npm test in frontend | 124 files linted, types and formatting passed, 10 unit tests passed |
| npm audit and npm audit --omit=dev | Both zero known vulnerabilities |
| npm run build in isolated production copies | Passed, 54 static pages |
| npm run test:e2e -- --workers=1 --reporter=dot | Edge 44 passed in 2.8 min, Firefox 44 passed in 4.1 min |
| Additional profiles.spec.ts reruns with in-flight refresh | Edge and Firefox, two theme cases each passed |

## Corrections during verification

The initial controlled test queried a stale revision. Revision 6 correctly conflicted after 7 committed. A JSX error and lint warning were fixed before the dashboard commit. Two funded matrix cases initially expected a cleared card. After the first ₹500 payment, ₹5 interest consumed part of the second ₹500 payment. The corrected assertions require ₹5 outstanding and ₹10,995 total principal paid across card and loan. The engine was unchanged. Edge first passed 42 of 44. Two assertions matched recovery text in both the dashboard and details. Targeting the recovery heading retained the check and the complete rerun passed. Supplementary Firefox runs stalled at onboarding once in dark mode and then in both themes. Inspection showed a blank first input. The test now waits for heading focus after the step transition and asserts every typed value. The longer browser journey has a five-minute test budget.

The results establish local integration only. Real provider login, inbox receipt, hosted deployment, maximum duration, sustained load and manual assistive technology checks remain open.
