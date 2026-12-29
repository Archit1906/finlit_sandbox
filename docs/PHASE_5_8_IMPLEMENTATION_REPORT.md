# Phase 5.8 decision timeline

At baseline 773185a, 138 backend and 10 frontend tests, pip check and inventory validation passed. Saved a fictional v7 session with a resolved emergency decision before editing. The authenticated timeline returned the recorded choice. Session detail, digest and monthly receipts matched the saved originals afterward.

The Saved Simulations workspace now exposes chronological activity, filters, pagination, recorded alternatives, immediate INR comparisons, signed journal instructions and separate recovery milestones. See [architecture](TECHNICAL_ARCHITECTURE.md). No simulation engine, source digest or schema changes. Earlier engines show recorded activity only. A pending item describes that historical checkpoint even after a separate resolution appears. Generic choices lack the crisis impact metadata. No rewind or alternative simulation.

PostgreSQL pytest test_timeline.py passed 6 cases including concurrent reads, ownership, ordering, paging, stale revision, historical shapes, ₹20,000 borrowing and ₹35,000 reserve payment. A ₹5,000 automatic transfer was excluded from immediate cost. Frontend lint, typecheck, formatting and 10 unit tests passed. Production browser coverage is combined with Phase 5.9.

On disposable PostgreSQL 17 with TestClient, a seeded v7 session with scheduled reserves and a loan produced 118 entries after 12 months and 250 after 36. The first two 12-entry page reads took 36.4 and 35.6 ms at 12 months, 93.8 and 90.1 ms at 36. Each read verifies full history. Page size limits transmission, not verification cost.
