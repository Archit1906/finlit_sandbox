# Phase 6.2 market data

Baseline 8e3802a passed 193 PostgreSQL-enabled backend tests, 10 frontend tests and inventory checks. [Approved policy](MARKET_DATA_ENGINE_SPECIFICATION.md) underpins the new schemas, engines and offline ingestion service in backend/app/*/market_data.py. Catalogue and simulation APIs expose bounded reads. No migration or real data.

The selected marketplace panel now offers synthetic observations, provenance, effective and release times, error recovery, a trend and accessible dated list. Deposits show terms. The UI resets on session or revision change. New observations.tsx uses the existing workspace transport. Public metadata does not require a simulation.

python -m pytest backend/tests/test_market_data.py backend/tests/test_catalogue.py -q --tb=short passed 37 tests on disposable PostgreSQL after fixing two initial failures from integer division producing a float in one trend segment. npm run typecheck, format:check and 10 unit tests passed. Lint suggested a template literal, now applied. Full regression and browser evidence is consolidated in the Phase 6.3 report. No provider, ingestion UI, historical dataset or trading capability is active.
