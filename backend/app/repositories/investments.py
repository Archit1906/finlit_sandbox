"""Server-owned activation and journal evidence."""
from sqlalchemy import text

from app.schemas.investments import Entry


def owned(db, header):
    return db.execute(text("""
        SELECT id FROM investment_accounts
        WHERE simulation_id=:id AND owner_digest=:owner_digest AND user_id=:user_id
          AND book_id=:book_id AND engine=:engine AND rules='investment-fixture-v1'
          AND catalogue='catalogue-v1' AND basis_policy='fifo-v1'
    """), dict(header, engine=header["versions"]["engine"])).scalar_one_or_none()


def history(db, account, book, after=0):
    rows = db.execute(text("""
        SELECT * FROM investment_entries
        WHERE account_id=:account AND book_id=:book AND cursor>:after ORDER BY cursor
    """), dict(account=account, book=book, after=after)).mappings()
    for row in rows:
        data = dict(row)
        for field in ("quantity","amount"):
            if data[field] is not None:
                data[field] = str(data[field])
        yield Entry(**data)


def activate(db, header, account):
    db.execute(text("""
        INSERT INTO investment_accounts(id,simulation_id,user_id,owner_digest,book_id,engine,rules,catalogue,basis_policy)
        VALUES (:account,:id,:user_id,:owner_digest,:book_id,:engine,'reference-v1','catalogue-v1','fifo-v1')
    """), dict(header,account=account,engine=header["versions"]["engine"]))


def append(db, e):
    db.execute(text("""
        INSERT INTO investment_entries(account_id,book_id,cursor,request_id,effective,kind,instrument,quantity,amount,related)
        VALUES (:account_id,:book_id,:cursor,:request_id,:effective,:kind,:instrument,:quantity,:amount,:related)
    """),e.model_dump())


def verify(db, header, context, cursor, partial):
    account = db.scalar(text("""
        SELECT id FROM investment_accounts WHERE simulation_id=:id AND user_id=:user_id
        AND book_id=:book_id AND owner_digest=:owner_digest AND rules='reference-v1' AND engine=:engine
    """),dict(header,engine=header["versions"]["engine"]))
    if not context.active and partial:
        return
    if account != (context.state.account if context.active else None):
        raise ValueError("Investment activation mismatch")
    if account:
        events = [e for e in history(db,account,header["book_id"]) if not partial or e.cursor<=cursor]
        if events != list(context.state.receipts.values()):
            raise ValueError("Investment history mismatch")


def verify_appended(db, header, context, postings):
    """The locked prefix was verified on load. Check all rows after that prefix."""
    expected = [context.state.receipts[posting.key] for posting in postings]
    actual = list(history(db, context.state.account, header["book_id"], postings[0].revision))
    if actual != expected:
        raise ValueError("Unexpected investment journal suffix")
