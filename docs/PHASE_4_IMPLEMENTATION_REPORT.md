# Phase 4 implementation report

21 December 2026 · Local integration review · Virtual funds only

## Executive summary and decision

**Local Phase 4 foundation gate passed.** The persistence and financial boundaries are ready for Phase 5 planning. Live deployment approval remains open pending provider and production checks.

The audit covered the guest release through the account-backed foundation. A returning owner recovered the same wallet, simulation checkpoint and two independent practice books after a guest claim and fresh login. All financial inputs were fictional. The migration rehearsal used three new databases on a separate PostgreSQL 17 cluster. No upgrade or failure injection touched the working database.

## Delivery history and files

| Phase | Commit | Main implementation |
| --- | --- | --- |
| 4.0 | [84f1383](https://github.com/Archit1906/finlit_sandbox/commit/84f1383) | Baseline audit of the guest release at eb429a3 |
| 4.1 | [50fe184](https://github.com/Archit1906/finlit_sandbox/commit/50fe184) | Auth.js, identity, sessions, guest ownership |
| 4.2 | [8e4a860](https://github.com/Archit1906/finlit_sandbox/commit/8e4a860) | Persistent profiles and immutable versions |
| 4.3 | [657a3de](https://github.com/Archit1906/finlit_sandbox/commit/657a3de) | Ledger, reconciliation and legacy adapters |
| 4.4 | [91d62d2](https://github.com/Archit1906/finlit_sandbox/commit/91d62d2) | Virtual wallet management |
| 4.5 | [e30f48d](https://github.com/Archit1906/finlit_sandbox/commit/e30f48d) | Session lifecycle, checkpoints and forks |
| 4.6 | [1d1a6c1](https://github.com/Archit1906/finlit_sandbox/commit/1d1a6c1) | Shared frontend transport and connected dashboard |
| 4.7 | First commit adding this report | Integration tests, migration rehearsal and reduced journal reads |

Through 4.6 Git recorded 55 added and 50 modified paths relative to the guest release. The implementation spans backend/app/{api,schemas,engines,services,repositories}, backend/migrations/versions, backend/tests, frontend/src/{app,components,features,lib}, frontend/e2e and documentation. For the exact cumulative manifest run `git diff --name-status eb429a3 $(git log -1 --diff-filter=A --format=%H -- docs/PHASE_4_IMPLEMENTATION_REPORT.md)`.

4.7 added this report, [migration rehearsal](../scripts/audit_migrations.py) and [integration and query tests](../backend/tests/test_phase4.py). It changed services/ledger.py and services/wallets.py under backend/app, README.md, TECHNICAL_ARCHITECTURE.md, DATABASE_SCHEMA.md, SIMULATION_RULES.md, IMPLEMENTATION_STATUS.md and QUALITY_AUDIT.md. No new DDL, public API, UI redesign or change to contributor rules.

## Architecture, API and frontend

Next.js hosts Auth.js, pages and same-origin API rewrites. FastAPI authorizes each private operation, delegates deterministic calculations to engines and persists financial commands in one PostgreSQL transaction. The shared client uses TanStack Query for server data and Zustand for transient UI state. It cancels requests, clears private data and reloads on session or workspace changes. Writes are never automatically replayed.

Under /api/v1/account, identity and me expose session state, claim and select manage workspaces and logout revokes sessions. Profiles support versioned edits and selection. Wallets provide account management, history and a verified overview. Simulations support cursor-based listing, retrieval and lifecycle commands. Existing life, education and markets routes retain guest support. See [architecture](TECHNICAL_ARCHITECTURE.md) for boundaries.

The dashboard displays the selected profile wallet and recent postings at one revision. Profile planning, example data, life sessions and independent equity remain separate. Saved sessions pin a profile version in a new book. Guests retain local profiles and cookie-backed server records. Only explicit revalidated drafts can be copied from local profile data.

## Security findings

- Auth.js uses Google subjects or a browser-bound Resend email challenge. Provider identity maps to a user UUID. Matching email does not merge different providers. FastAPI requires an active user and a current, unrevoked database session for private resources.
- Tests covered invalid and expired sessions, revocation, disabled accounts, mismatched headers, object ownership, rejected role inputs, untrusted draft fields, account switching and cache isolation. Privileged product routes remain closed.
- Claims require the guest cookie and authenticated context. Races and retries resolve to a single claim. Switching context does not transfer balances. Separate life, learning and market contexts were exercised.
- Auth.js challenge, CSRF, origin rejection and request limits were exercised. FastAPI checks JSON and configured origin on authenticated writes. CORS is configured for explicit GET origins without credentials. Tests checked hostile preflight and production HTTPS enforcement. Loopback test cookies were HttpOnly and SameSite Lax.
- Root .env and frontend/.env.local were ignored. No private key or dump files were tracked in the reviewed paths. Server-side provider settings remain separate from the public API URL. External penetration testing and historical secret scanning were outside the review.

## Financial integrity

INR and prices use decimal paise, whole shares and up to eight crypto decimals. Half-even rounding and size limits are defined in [simulation rules](SIMULATION_RULES.md). Signed postings balance per commodity. Holds move value out of available funds. Net worth counts settled cash including holds once, plus marked investments less principal. Marks cannot fund transfers.

Tests covered opening savings and debt, transfer conservation, insufficient funds, holds, precision and overflow, retries and conflicting keys, concurrent operations, rollback, reversal, journal drift, branch isolation, frozen inputs and point-in-time market data. A new flow transferred ₹123.45 from bank to savings, paused and resumed a separate session, submitted stock and crypto orders, signed out, claimed a guest run, switched workspace and verified the original records in a new session. Backend fixtures issue test sessions. Browser checks exercise the Auth.js callback separately.

## Database and preservation

0001–0004 remain authoritative for medical runs, branches, synthetic markets and learning. 0005–0006 add identity, sessions, contexts, challenges and drafts. 0007 pins profile versions, 0008 stores balanced books and projections, 0009 links wallets and 0010 stores sessions and checkpoints. Legacy adapters replay records without importing them twice.

The rehearsal used Git archive of eb429a3 to write two runs, eight entries, one branch, two practice books, two events and one learning attempt at 0004_learning. An induced table collision at 0010 rolled the upgrade back to 0004. After correcting the disposable fixture, two upgrades to head and a custom-format pg_dump and pg_restore into an empty database preserved all 16 rows. Definitions matched the fresh install with 64 public indexes and 149 constraints. Backup testing covered the guest fixture and upgraded schema. It did not simulate a production disaster or restore external identity services. See [recovery procedure](DATABASE_SCHEMA.md).

## Performance findings

SQLAlchemy statement counts per request on disposable PostgreSQL. The library used two-item pages. The wallet had two opening entries and one transfer for the history check.

| Request | SQL before → after | Journal reads before → after |
| --- | --- | --- |
| Library first page | 5 → 5 | 0 → 0 |
| Next page | 6 → 6 | 0 → 0 |
| Session detail | 13 → 13 | 1 → 1 |
| Transfer | 47 → 40 | 4 → 3 |
| Account history | 19 → 14 | 2 → 1 |
| Dashboard overview | 26 → 21 | 2 → 1 |

The library uses a user/workspace/date/UUID index and a latest checkpoint lookup by simulation and revision. The library used the same five and six statements at 100 and 1,000 sessions for one owner. Wallet history and overview now collect a bounded result during full replay. Transfers reuse locked account metadata before the ledger's own checks. A transfer still reads the last tick and verifies before and after posting. Cursor pagination bounds responses. It does not bound replay CPU or memory. Large journals, lock contention under sustained load and multi-year throughput remain unmeasured.

## Commands and outcomes

Run from the repository root with the backend virtual environment, PostgreSQL tools and disposable configuration described in [README](../README.md). Browser runs used one worker, isolated API and auth connections, fictional credentials, seeded verification challenges and a matching app origin for each browser.

| Command or configuration | Observed result |
| --- | --- |
| python -m pip check | No broken requirements |
| python -m pytest backend -q -ra | 82 passed, zero skipped. One Starlette TestClient deprecation warning |
| python -m pytest backend/tests/test_phase4.py -qs | Two passed with FINLIT_AUDIT_SIZE set to 100. Both passed again at 1,000 including rejection of projection drift. |
| python -m alembic -c backend/alembic.ini current and heads | 0010_simulations, single head |
| python scripts/audit_migrations.py | Fresh, failed, repeated upgrade, restore and comparisons passed |
| python scripts/check_inventory.py | 14 modules and 114 IDs, titles and priorities matched |
| python -m unittest scripts.test_start_local and start.bat --no-browser | Three passed and existing listeners detected. Restarted both services at 0010_simulations. Health, dashboard and identity returned 200. Unauthenticated profile and wallet requests returned 401 on private routes. |
| npm.cmd --prefix frontend run typecheck, lint, format:check, test | All passed, 118 files linted and 10 unit tests |
| npm.cmd ci --offline --no-audit --no-fund then npm.cmd run build in isolated frontend copy | Production build passed, 56 static pages generated |
| npm.cmd run test:e2e -- --workers=1 --reporter=dot in frontend, PLAYWRIGHT_CHANNEL=msedge | 45 passed, zero skipped on dev server port 3100. All six affected profile and finance tests passed again after optimization. |
| Same command with PLAYWRIGHT_FIREFOX=1 and PLAYWRIGHT_PRODUCTION=1 | 45 passed, zero skipped on port 3101 with optimized backend |

Browser coverage included axe scans, keyboard interaction, reduced motion, mobile and desktop layouts, navigation boundaries, both themes, session expiry and isolation. Automated scans do not establish full WCAG conformance.

## Inventory and readiness

[All 114 feature rows](IMPLEMENTATION_STATUS.md) remain unchanged. Eight Tested, 59 In progress, 27 Planned and 20 Deferred. Infrastructure checks confer no new product-feature status.

Real Google consent and Resend inbox delivery, production TLS and cookie behavior, manual screen reader testing and physical device switching remain unverified. Repeat those checks before a live rollout. Monthly processing, integrated trading and staff tools remain outside this release. Phase 5 has not started.
