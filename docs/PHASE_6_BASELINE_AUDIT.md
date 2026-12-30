# Phase 6.0 baseline audit

Starting point 07758ba on main. The active roadmap is the implementation tracker and Phase 5 evidence register. Feature 4.1 starts Planned. Keep the Phase 4.8 retirement manifest and all original IDs. The V2.0 workspace already has a selected-session navigation bar, responsive detail panels and semantic focus styles.

| Existing path | Decision |
|---|---|
| backend/app/engines/quotes.py and ledger.py | practice-inr-v1 uses fixed observations on a short synthetic clock. ledger-inr-v1 builds MARKET from those symbols at import. Preserve whole shares, paise and old eight-place units needed for replay. Do not append catalogue symbols |
| api, services and repositories/markets.py | Practice reads can lock and initialize a book. Never call them to browse. Preserve the event validator and independent order workflow |
| Wallet and simulation services | Wallet investment cash already exists in a different book. Session checkpoints bind ledger and frozen profile. No implicit asset migration or edits to v1–v7 |
| engines/health.py and overview.py | Closed scores exclude unsupported evidence. Previews and catalogue entries cannot supply positions or change net worth |
| frontend/src/features/markets and workspace | Preserve practice desk, quote charts and portfolio. Reuse selected-session navigation, API transport, input styles and disclosure pattern. Keep search and comparison transient |

Baseline verification on disposable PostgreSQL 17 after Alembic upgrade head ran python -m pytest backend -q --tb=short with 173 passes in 91.35 s and one Starlette TestClient deprecation warning. npm --prefix frontend test passed 10. pip check and python scripts/check_inventory.py passed. Windows initdb required a temporary password file instead of stdin. The retry succeeded. No working database changes.

[Investment architecture](INVESTMENT_ARCHITECTURE.md) defines the proposed contracts. An immutable validated application seed is sufficient for six educational classes. Historical sourcing, calendars, financial execution and new ledger versions remain outside this release.
