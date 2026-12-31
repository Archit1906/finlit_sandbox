# Phase 6.5 SIPs

Following 6bbcdb3, [monthly mandate contracts](SIP_ENGINE_SPECIFICATION.md) extend execution and simulation schemas, services, API, the new sip.py engine and the portfolio, order and mandate UI. Existing immutable checkpoints and posting references persist the instructions. No additional migration. The confirmed processing service reuses the acquisition, hold and FIFO path.

python -m pytest backend/tests/test_execution.py backend/tests/test_sip.py -q --tb=short passed five PostgreSQL scenarios. They exercise January 31, leap February, March restoration, April clamping, exclusive simulation end, inclusive mandate end, pauses, modification, cancellation, duplicate requests, missing reference, insufficient cash and fresh-client replay. Frontend lint, typecheck, formatting and 10 unit tests passed. Integrated browser and backend gate follows in 6.6.

Manual processing remains required. No real fund order, background scheduler, automatic monthly processing or silent retry.
