# Phase 4.8 removal and preservation manifest

Baseline 29efbbf. Original IDs stay stable. The Word and PDF sources and Phase 4.0–4.7 reports remain historical evidence. The following decisions precede code edits.

| Area | Retire | Preserve and compatibility boundary |
| --- | --- | --- |
| 1.5 | Persona defaults, picker, validation requirement and visible summary | Accept old difficulty metadata in draft and profile contracts. Keep immutable financial_profile_versions, life_profile_inputs, simulation_sessions and simulation_checkpoints unchanged. Read old localStorage records without rewriting them. |
| 5.2 | Inventory and roadmap only. No standalone API, schema or UI found | All other debt, credit, fees and repayment logic |
| 10 | Lab router, projection engine, Next rewrite, laboratory page and scenarios | Redirect bookmarks to health. Keep insights, planning, intelligence reports, comparison, what-if, investment risk, strategy benchmarking and simulation random state. |
| 14 | Spot desk, order entry, navigation, search results, market and practice APIs, new integrated crypto accounts and three token challenges (token, launch, pump) | Keep stock execution, charts, watchlists, equity analytics and practice isolation. Preserve practice_books, practice_events, wallet_accounts, ledger tables, account_contexts and learning_attempts. Keep archived price and unit definitions for replay. Never redirect an order to stocks. |
| Regression | Replace retired product scenarios with route and rejection checks | Keep ledger precision, guest migration fixture, old profile inputs, stock orders and existing learning version. Shared practice claims retain original ownership. |
| Data | No drops, updates or migration edits | 0001–0010 remain intact. Legacy bookmarks, selected accounts, old attempts, stored practice presets and historical summaries need read compatibility. No balances merge. |

## Retired inventory at baseline

| Original ID | Feature | Priority | Previous status |
|---|---|---|---|
| 1.5 | Difficulty modes | P1 | In progress |
| 5.2 | Buy Now, Pay Later simulator | P0 | Planned |
| 10.1 | Monte Carlo simulation | P1 | In progress |
| 10.2 | Financial goal probability calculator | P1 | In progress |
| 10.3 | Financial stress testing | P1 | In progress |
| 10.4 | Retirement planning simulator | P2 | Deferred |
| 10.5 | Portfolio optimization laboratory | P2 | Deferred |
| 10.6 | Financial disaster prediction | P2 | Deferred |
| 14.1 | Cryptocurrency marketplace | P0 | In progress |
| 14.2 | Virtual crypto wallet | P0 | In progress |
| 14.3 | Crypto spot trading | P0 | In progress |
| 14.4 | Cryptocurrency trading pairs | P0 | In progress |
| 14.5 | 24/7 market engine | P0 | In progress |
| 14.6 | Advanced crypto charting | P0 | In progress |
| 14.7 | Cryptocurrency order book and market depth | P1 | In progress |
| 14.8 | Cryptocurrency information dashboard | P1 | In progress |
| 14.9 | Cryptocurrency market heatmap | P1 | In progress |
| 14.10 | Crypto staking simulator | P2 | Deferred |
| 14.11 | Cryptocurrency crisis simulator | P1 | In progress |
| 14.12 | Crypto fraud awareness | P1 | Tested |
| 14.13 | Cryptocurrency portfolio analytics | P0 | In progress |
| 14.14 | Cryptocurrency historical replay | P1 | In progress |
| 14.15 | Crypto DCA simulator | P1 | Planned |
| 14.16 | Crypto futures and leverage simulator | P2 | Deferred |

## Reference index before changes

Paths and matching baseline lines from the tracked tree. Includes shared tests and historical notes. Browser Web Crypto identifiers are unrelated to the market simulator. Shared API dependencies also include backend/app/api/{markets,ledger,wallets}.py, services/{markets,ledger_adapters,learning}.py, repositories/{markets,learning}.py and frontend/src/lib/api.ts. Workspace preview URLs are handled by frontend/next.config.mjs before the static workspace route. The empty data/crypto/.gitkeep marker is retired. NumPy remains required by simulations.py for the PCG64 checkpoint state. No dedicated provider, secret or external market dependency is required.

- `README.md` · 3, 28, 78, 192, 198
- `backend/app/api/account.py` · 9, 38
- `backend/app/api/education.py` · 50
- `backend/app/api/lab.py` · 5, 29
- `backend/app/engines/academy.py` · 44, 100, 109
- `backend/app/engines/ledger.py` · 13, 123
- `backend/app/engines/markets.py` · 5, 98, 99, 102, 159
- `backend/app/engines/quotes.py` · 19, 20, 52
- `backend/app/engines/spot.py` · 6, 10
- `backend/app/engines/wallets.py` · 7
- `backend/app/main.py` · 13, 64
- `backend/app/schemas/ledger.py` · 9
- `backend/app/schemas/markets.py` · 8
- `backend/app/schemas/profiles.py` · 13, 28
- `backend/app/schemas/simulations.py` · 10, 98
- `backend/app/schemas/wallets.py` · 11
- `backend/app/services/ledger.py` · 71
- `backend/app/services/simulations.py` · 23
- `backend/migrations/versions/0002_markets.py` · 13
- `backend/migrations/versions/0008_ledger.py` · 13
- `backend/migrations/versions/0009_wallets.py` · 26
- `backend/tests/test_identity.py` · 168
- `backend/tests/test_integration.py` · 15
- `backend/tests/test_intelligence.py` · 13, 23, 24, 33
- `backend/tests/test_learning.py` · 18
- `backend/tests/test_ledger.py` · 101, 144, 234
- `backend/tests/test_markets.py` · 15, 80, 81, 82, 88, 121
- `backend/tests/test_phase4.py` · 9, 26
- `backend/tests/test_planning.py` · 28
- `backend/tests/test_profiles.py` · 15
- `backend/tests/test_wallets.py` · 56, 119, 121, 174
- `docs/COMPLETE_FEATURE_LIST.docx` — original source, preserve
- `docs/DATABASE_SCHEMA.md` · 15, 35, 56
- `docs/IMPLEMENTATION_STATUS.md` · 14, 15, 43, 50, 57, 60, 70, 77, 81, 92, 97, 109, 121, 127, 133, 137, 141, 147, 149, 172, 182, 186, 200, 228, 275, 324, 328, 330, 332, 383, 387, 388, 389, 390, 392, 393, 394, 395, 396, 397, 398, 399, 400, 401, 402, 416, 448
- `docs/PHASE_4_BASELINE_AUDIT.md` · 11, 23, 24, 36, 47, 53, 79, 87, 107, 108, 109, 114, 122, 147, 170, 182
- `docs/PHASE_4_IMPLEMENTATION_REPORT.md` · 46, 48, 82, 93
- `docs/PROJECT_ANALYSIS.docx` — original source, preserve
- `docs/PROJECT_OVERVIEW.pdf` — original source, preserve
- `docs/SIMULATION_RULES.md` · 9, 44, 71
- `docs/TECHNICAL_ARCHITECTURE.md` · 50, 100, 102, 163, 165, 167, 173, 195
- `docs/UI_UX_SPECIFICATION.md` · 3, 6, 41, 42, 56, 58, 61, 64, 70, 79
- `frontend/e2e/finance.spec.ts` · 87
- `frontend/e2e/intelligence.spec.ts` · 82, 83, 101
- `frontend/e2e/markets.spec.ts` · 20, 27, 29, 48
- `frontend/e2e/public.spec.ts` · 84, 101
- `frontend/e2e/quality.spec.ts` · 23, 25, 26, 105, 112, 113, 116
- `frontend/e2e/workspace.spec.ts` · 51, 55, 116
- `frontend/next.config.mjs` · 15
- `frontend/src/app/(finance)/intelligence/[...parts]/page.tsx` · 3, 15, 16, 17, 32, 33
- `frontend/src/app/(finance)/intelligence/insights.css` · 62
- `frontend/src/app/(finance)/markets/[[...parts]]/page.tsx` · 13, 50, 54, 64, 66, 67
- `frontend/src/app/(finance)/markets/markets.css` · 296, 302, 310
- `frontend/src/app/(public)/about/page.tsx` · 20, 37
- `frontend/src/app/(public)/how-it-works/page.tsx` · 17
- `frontend/src/app/(public)/page.tsx` · 6, 27, 28, 30, 33, 36
- `frontend/src/components/layout/application-shell.tsx` · 38, 39, 154, 155
- `frontend/src/components/layout/command-palette.tsx` · 22
- `frontend/src/components/layout/navigation.ts` · 25, 27, 69, 83
- `frontend/src/features/auth/account.tsx` · 16
- `frontend/src/features/finance/wallet.tsx` · 14
- `frontend/src/features/intelligence/laboratory.tsx` · 57, 71, 73, 75, 78, 81, 84, 88, 99
- `frontend/src/features/intelligence/reports.tsx` · 143
- `frontend/src/features/learning/academy.tsx` · 193
- `frontend/src/features/markets/crypto.tsx` · 4, 42, 47, 88
- `frontend/src/features/markets/desk.tsx` · 7, 140, 149, 150, 152, 156, 183, 366, 367
- `frontend/src/features/markets/model.ts` · 3
- `frontend/src/features/markets/ticket.tsx` · 34, 137, 155, 160
- `frontend/src/features/public/profiles.ts` · 6, 12, 18, 20, 25, 27, 28, 38, 39, 59, 81, 131
- `frontend/src/features/public/review.tsx` · 74, 75
- `frontend/src/features/public/setup-flow.tsx` · 22, 155, 165, 323, 407, 410, 412, 415
- `frontend/src/features/workspace/timelines.tsx` · 24, 218
- `scripts/audit_migrations.py` · 19, 31
- `scripts/check_inventory.py` · 33
