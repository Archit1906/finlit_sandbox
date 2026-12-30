"""No initialization path. Only the test harness inserts dormant accounts."""
from sqlalchemy import text

from app.schemas.investments import Entry


def owned(db, header):
    return db.execute(text("""
        SELECT id FROM investment_accounts
        WHERE simulation_id=:id AND owner_digest=:owner_digest AND user_id=:user_id
          AND book_id=:book_id AND engine=:engine AND rules='investment-fixture-v1'
          AND catalogue='catalogue-v1' AND basis_policy='fifo-v1'
    """), dict(header, engine=header["versions"]["engine"])).scalar_one_or_none()


def history(db, account, book):
    rows = db.execute(text("""
        SELECT * FROM investment_entries
        WHERE account_id=:account AND book_id=:book ORDER BY cursor
    """), dict(account=account, book=book)).mappings()
    for row in rows:
        data = dict(row)
        for field in ("quantity","amount"):
            if data[field] is not None:
                data[field] = str(data[field])
        yield Entry(**data)
