# Phase 6.9 · Integration verification

[Phase 6 final audit](PHASE_6_FINAL_AUDIT.md) records controls, open risks and latency. [Feature review](PHASE_6_FEATURE_AUDIT.md) maps the original requirements. This commit follows 2edbbcb (monthly close) and 15d1243 (workspace). Baseline 95a288d passed 227 backend and ten frontend tests. The only active feature promotion is 4.4 for the approved simulation scope.

## Reproduction

Run Python commands from the repository root using backend/.venv. Use a **disposable** PostgreSQL 17 database and set FINLIT_DATABASE_URL and FINLIT_TEST_DATABASE_URL to that same instance, FINLIT_ENVIRONMENT=test and FINLIT_AUTH_ENABLED=false for pytest. Browser verification uses the test API with authentication enabled, disposable local Auth.js sessions, matching AUTH_DATABASE_URL and FINLIT_IDENTITY_TEST_DB, fictional provider settings and test-specific AUTH_URL and FINLIT_APP_ORIGIN. Never put working credentials into test configuration.

| Command | Result |
| --- | --- |
| python -m pip check | No broken requirements |
| python -m unittest scripts.test_start_local | 3 passed |
| python scripts/check_inventory.py | All 114 source IDs accounted for, 12 active modules and 46/30/14 active split |
| python -m pytest backend/tests/test_automatic.py backend/tests/test_sip.py backend/tests/test_execution.py backend/tests/test_valuation.py -q --tb=short | 15 passed |
| python -m pytest backend -q --tb=short | 235 passed in 237.08 s with one deprecation warning. Previous full collection passed 234 cases before adding the restart regression. |
| alembic -c backend/alembic.ini upgrade head, current, upgrade head --sql | Upgraded, 0013_automatic head and offline SQL generation passed |
| python scripts/audit_migrations.py | Fresh installation, 71 indexes and 172 constraints. Preserved two runs, eight entries, one branch, one learning attempt, two practice books and two events. Restored head. |
| python -m pytest backend/tests/benchmark_investments.py -q -s --tb=short with FINLIT_BENCH_DISPOSABLE=yes | 1 passed in 608.24 s. This opt-in benchmark is outside normal collection. Memory instrumentation corrected and verified separately. |
| uvx pip-audit -r backend/requirements.txt --no-deps --disable-pip --progress-spinner off | Exit 1. Pillow 13.0.0 flagged with no listed fix. Audited pinned requirements only. The tool recommends fully hashed dependencies. |
| npm --prefix frontend audit | Zero reported vulnerabilities |
| npm run lint, npm run typecheck, npm run format:check, npm test in frontend | 131 lint targets, TypeScript and formatting passed. Ten tests in three files passed. |
| npm run build in the isolated frontend | Next production build passed, 54 pages |
| python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8069 --no-access-log | Isolated final API for both browsers |
| npm run test:e2e -- --workers=1 --reporter=dot with PLAYWRIGHT_PRODUCTION=1, PLAYWRIGHT_CHANNEL=msedge and PLAYWRIGHT_FIREFOX=0 | 44 passed uninterrupted in 7.5 minutes after a successful focused profiles.spec.ts -g light run |
| Same command with PLAYWRIGHT_FIREFOX=1 | 44 passed uninterrupted in 11.9 minutes |

The isolated Next servers ran on 3100 and 3101 using the same production build and API. The new profiles.spec.ts journey uses the normal event preview to select a fictional session whose first period requires a decision. The loop is bounded and fails if no qualifying session is found. It never rewrites a seed or skips a failed action. It exercises both themes, mobile and desktop, keyboard, reduced motion, automated axe scans, confirmations, real virtual-fund orders, order history, partial redemption, withdrawal, monthly resolution and completed history. Existing tablet checks remain. Manual screen-reader testing, live provider integration and sustained production load are unverified.

## Recovery and diagnostic record

- Initial disposable initdb did not accept stdin as its password file. A temporary password file was removed immediately after initialization. One environment probe ran in a redirected sandbox and could not locate the temporary key. Reran the independent checks without that dependency.
- The first continuation test omitted the session header after copying cookies. The server correctly refused it. The regression checks that refusal, then continues with the established authenticated session header. The first workspace lint run identified a generic region and a scroll tab stop. A named section and narrow keyboard scrolling exception resolved it.
- Starlette issued an httpx TestClient deprecation warning. Browser logs include the negative authentication tests and a NO_COLOR/FORCE_COLOR warning. No real provider credentials were used.
- Additional migration rehearsal on disposable 0012_execution compared row counts and ordered row fingerprints for simulation_sessions, simulation_checkpoints, ledger_transactions, investment_accounts and investment_entries. Executed a failing transaction after dropping the old constraint, verified rollback, upgraded to head twice, used pg_dump -Fc and pg_restore -e into another database and compared all five fingerprints again. No working history was used for this rehearsal.
- The audit changed the FIFO invariant path, repository suffix query and monthly service check. Added backend/tests/benchmark_investments.py, extended test_automatic.py and frontend/e2e/profiles.spec.ts and updated README, architecture, database, rules, implementation and quality records.

## Local deployment

After the verification runs the approved upgrade advanced local finlit from 0012_execution to 0013_automatic. Sessions, checkpoints, ledger transactions, investment accounts and investment entries each remained at zero. Only the disposable database proved populated migration compatibility. The Windows launcher rebuilt 54 pages and started both services. Saved Simulations returned 200, the health check returned ok and OpenAPI includes create_invest_auto_events. Both FastAPI and Next returned the same fictional January 3, 2028 NAV and denied anonymous performance, portfolio and session-observation reads with 401. The temporary API, web build, disposable cluster and temporary credentials were removed.
