# Phase 6.3 investment accounts and portfolio accounting

## Outcome and boundaries

[Phase 6.2 commit 967bb31](https://github.com/Archit1906/finlit_sandbox/commit/967bb31) added [synthetic references and offline import validation](MARKET_DATA_ENGINE_SPECIFICATION.md). Phase 6.3 adds [account and posting contracts](INVESTMENT_ACCOUNTING_SPECIFICATION.md) with explicit approval for FIFO and isolated fixture-only initialization. No engine, trading, historical provider or real portfolio was activated. No current session can create an investment account. No new model consumes life-event randomness or contributes diversification evidence.

- backend/app adds investments.py modules under schemas, engines, repositories and services. api/simulations.py exposes only the private GET portfolio read. 0011_investments adds a reference index, two immutable tables and integrity triggers. Account and request identities are unique. No backfill or extra cash projection.
- The simulation workspace adds portfolio.tsx, navigation and styles. It checks the current revision on demand, displays unsupported status, distinguishes unavailable amounts from empty results, provides an accessible path to the marketplace and prepares transaction paging and position detail. The holdings table has no real populated sessions yet.
- test_investments.py exercises balanced fixture drafts, journal references, settlement, partial FIFO allocation, complete exhaustion, reservation mismatch, independent stock state, authorization, same-key retries, concurrent creation and rollback. test_simulations.py checks original and branch book identity. test_market_data.py also verifies configured holidays and OHLCV validity. profiles.spec.ts exercises data retries, publication history and an intercepted gap response, unsupported account state, absence of invented valuation and keyboard navigation.

## Verification log

| Command or procedure | Observed result |
|---|---|
| python -m pytest backend -q --tb=short on disposable PostgreSQL 17 | 220 passed in 117.37 s on the final rerun. Starlette TestClient transport deprecation warning |
| Targeted investment and simulation tests | 16 passed. Market data and investment rerun with additional database and holiday assertions passed 27 |
| python -m pip check and python -m unittest scripts.test_start_local | Requirements consistent and 3 launcher tests passed |
| Alembic upgrade head, current, upgrade head --sql and python scripts/audit_migrations.py | 0011_investments. Fresh catalog 71 indexes and 172 constraints. Deliberate failed upgrade rolled back. Repeat upgrade and restore preserved 2 runs, 8 life entries, a branch, a learning attempt, 2 practice books and 2 practice events |
| npm run lint, npm run typecheck, npm run format:check, npm test, npm audit | 127 files linted, type and format checks passed, 10 unit tests passed, 0 npm findings. Corrected a CSS specificity warning and replaced a redundant ARIA region and tab stop with a named section |
| npm run build and npm run test:e2e -- --workers=1 --reporter=dot | Both production builds generated 54 pages. Edge 44 passed in 4.6 minutes. Firefox 44 passed in 6.8 minutes |
| python scripts/check_inventory.py | 90 active across 12 modules, 46/30/14 priority mapping and 24 retired IDs preserved |

Browser checks used synthetic authenticated identities, both themes, keyboard, reduced motion, responsive layouts and automated accessibility scans. No real provider login, manual assistive technology certification or production load testing. Existing dependency follow-ups in the Phase 5 audit remain separate from pip consistency checks.

The approved local upgrade advanced finlit from 0010_simulations to 0011_investments. Session, checkpoint and ledger transaction counts were unchanged. Both new tables were empty. Verification of populated histories used the disposable database.

After start.bat rebuilt and restarted both services, Saved Simulations returned HTTP 200. FastAPI and the Next proxy returned the same fictional-inr-v1 NAV effective January 3, 2028 at 18:00 IST and published at 21:00. Both denied anonymous portfolio and session observation requests with HTTP 401. Temporary services and test data were removed.

## Readiness

Ready for a Phase 6.4 design review. Execution still requires explicit approval of a compatible engine, account activation, funding and reservation transitions, price and fill rules, commodity registry, calendars, settlement, fee allocation and replay contracts. Real historical licensing and durable authorized data imports remain open. No execution or portfolio valuation has been implemented. 4.1, 4.2 and 4.3 remain In progress.
