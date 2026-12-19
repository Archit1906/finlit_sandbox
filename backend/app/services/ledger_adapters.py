from fastapi import HTTPException

from app.engines.ledger_adapters import adapt
from app.repositories import ledger, life, markets
from app.services.access import owned_run, require_owned


def read(engine, credentials, *, run_id=None, market=None, **window):
    with engine.begin() as db:
        owner = credentials.owner(db, "practice" if market else "life")
        branch = None
        if market:
            record = require_owned(ledger.practice(db, owner, market))
            rows = markets.history(db, record["id"])
        else:
            record = owned_run(db, owner, run_id)
            branch = life.branch(db, run_id, owner)
            rows = life.entries(db, run_id)
        try:
            return adapt(record, rows, branch=branch, **window)
        except (ArithmeticError, LookupError, TypeError, ValueError) as exc:
            raise HTTPException(409, "Journal version, revision or reconciliation unavailable.") from exc
