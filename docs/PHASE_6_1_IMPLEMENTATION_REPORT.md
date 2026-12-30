# Phase 6.1 asset marketplace

## Delivered

Architecture review [a50b8dc](https://github.com/Archit1906/finlit_sandbox/commit/a50b8dc) precedes this release. [Architecture contracts](INVESTMENT_ARCHITECTURE.md) and [source criteria](MARKET_DATA_SOURCE_EVALUATION.md) distinguish future capabilities from the running system.

In Saved Simulations, open a life session and select Marketplace. Browse six fictional instruments, search by symbol or name, inspect their terms and compare two across categories. Labels explain current availability and exposure. The disclosure is accessible from historical sessions without creating a position. The existing market simulator remains separate.

| Symbol | Instrument | Illustrative metadata |
|---|---|---|
| SIM-LOOM | Loomfin Textiles | Whole shares, sector and industry |
| SIM-GROVE | Grovepath Blend | NAV, SIP and lump sum eligibility, ₹500 minimum, 0.001 unit |
| SIM-ARC | Arcfield Index Basket | Whole ETF units and tracking objective |
| SIM-HAVEN | Havenfold Term | ₹1,000 minimum, simple annual 6%, 12 months |
| SIM-SPAN | Spanleaf Transit Note | ₹1,000 denomination, annual 7% coupon, 36 months |
| SIM-DUNE | Dunegrain Gold Link | Reference per gram, 0.001 gram |

backend/app/schemas/catalogue.py defines frozen, class-specific terms and the response union. backend/app/repositories/catalogue.py separates revisions from visibility. backend/app/api/catalogue.py exposes only GET operations, registered in main.py. [API contract](TECHNICAL_ARCHITECTURE.md#phase-61-public-instrument-reads). The Next rewrite forwards the public route. marketplace.tsx in the existing workspace uses the shared API client, query cancellation, fields, buttons and exact INR formatter. Navigation and lifecycle remain separate. No financial providers, new secrets, dependencies or database migrations.

## Integrity and compatibility

- backend/tests/test_catalogue.py pins the v1 response digest, duplicate detection, visibility, synthetic labels, class constraints, search, paging, retirement exclusions and unknown-version failures. SIM- symbols fail the ledger resolver. Historical practice stock and retired replay scales remain unchanged.
- Authorized test sessions with ₹1,00,000 opening bank retained their original running state across all category searches and detail reads. A second identity could read identical public terms but received 404 for the private session. An SQL listener observed no statements during browsing. Paused and completed cases also retained the same overview including digest, cursor, clock, balances, score evidence and random state. Journal responses and separate practice account responses matched before and after. No holdings, postings, generated income, fees, valuation or clock advances.
- Existing v1–v7, monthly, debt, savings, event, medical, practice, score, authorization, ledger and concurrency regressions ran unchanged. No original checkpoint was rewritten. Tests used disposable data, without inspecting personal balances.
- The 12-module roadmap retains 46 P0, 30 P1 and 14 P2 features and 24 retired IDs. Only 4.1 moved from Planned to In progress. No historical prices, funds, SIP execution or diversification score are implied.

## Verification

| Check | Result |
|---|---|
| python -m pytest backend -q --tb=short | 193 passed in 49.22 s with disposable PostgreSQL 17, including 20 new tests. Starlette TestClient deprecation warning |
| python -m pytest backend/tests/test_catalogue.py -q --tb=short | 20 passed after adding independent book, journal and lifecycle comparisons |
| python -m pip check and python -m unittest scripts.test_start_local | Dependencies consistent and 3 launcher tests passed |
| alembic -c backend/alembic.ini current and upgrade head --sql | 0010_simulations at head, SQL generated |
| python scripts/audit_migrations.py | Fresh 64 indexes and 149 constraints. Failed upgrade rollback, repeated guest upgrade and restore passed. Compared two runs, eight entries, one branch, one learning attempt, two practice books and two events |
| python scripts/check_inventory.py | All 114 source IDs accounted for |
| frontend npm run lint, typecheck, format:check, npm test, npm audit | 125 files linted, types and formatting passed, 10 unit tests passed, zero npm findings. Scoped one CSS selector after a specificity warning |
| npm run build | Both isolated production builds generated 54 pages |
| npm run test:e2e -- --workers=1 --reporter=dot | Edge 44 passed in 5.3 min and Firefox 44 passed in 9.3 min. Both targeted Edge profiles.spec.ts cases also passed |

frontend/e2e/profiles.spec.ts checks a deliberately interrupted catalogue read, explicit retry, filter, no matches, keyboard navigation, comparison across categories, fictional coupon disclosure, unchanged financial overview and session switching. The account test uses synthetic sessions, reduced motion, 1440 px light and 320 px dark layouts, horizontal overflow assertions and axe scans including contrast.

The approved local start.bat --no-browser launch connected to schema 0010_simulations. Saved Simulations returned 200. Both FastAPI and the Next proxy returned six catalogue-v1 entries with execution disabled, and resolved SIM-ARC. Anonymous private overview returned 401. The disposable cluster and frontend copies were removed.

## Limits and readiness

Ready for review of Phase 6.2 requirements only. Market data, instrument calendars, corrections, provider licensing and release windows remain undecided. Future execution needs separate approval for supported engines, rounding and ledger scales, basis, fees and settlement. Catalogue risk labels are educational and cash minima are unspecified where quote-dependent. No live Google or Resend rehearsal, manual screen-reader certification or production-load claim. Prior backend dependency findings remain tracked in the [Phase 5 audit](PHASE_5_FINAL_AUDIT.md).
