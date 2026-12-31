"""All functions operate on the caller's transaction and locked book."""
from decimal import Decimal

from sqlalchemy import text

from app.engines.ledger import VERSION, places
from app.engines.quotes import VERSION as INPUT_VERSION


def create(db, owner, spec, investment=False):
    return db.scalar(text("""
        INSERT INTO ledger_books(id,owner_digest,purpose,currency,version,input_version,parent_id,fork_revision)
        VALUES (:id,:owner,:purpose,'INR',:version,:inputs,:parent_id,:fork_revision)
        ON CONFLICT (id) DO NOTHING RETURNING id
    """), dict(spec.model_dump(), owner=owner, version="ledger-life-v2" if investment else VERSION, inputs="fictional-inr-v1" if investment else INPUT_VERSION))


def lock(db, owner, book):
    return db.execute(text("""
        SELECT id,owner_digest,purpose,version,input_version,parent_id,fork_revision,revision,currency,created_at
        FROM ledger_books WHERE id=:book AND owner_digest=:owner FOR UPDATE
    """), dict(book=book, owner=owner)).mappings().first()


def receipt(db, book, key):
    return db.execute(text("""
        SELECT revision,fingerprint FROM ledger_receipts WHERE book_id=:book AND request_id=:key
    """), dict(book=book, key=key)).mappings().first()


def history(db, book, after=0, through=None):
    return db.execute(text("""
        SELECT t.revision,t.kind,t.tick,t.command,t.actor_id,t.recorded_at,t.reversal_of,t.price_inr,
               r.request_id,r.fingerprint,
               jsonb_agg(jsonb_build_array(p.commodity,p.account,p.amount::text)
                         ORDER BY p.commodity,p.account) AS legs
        FROM ledger_transactions t JOIN ledger_receipts r USING(book_id,revision)
          JOIN ledger_postings p USING(book_id,revision)
        WHERE t.book_id=:book AND t.revision>:after
          AND t.revision<=coalesce(CAST(:through AS bigint),9223372036854775807)
        GROUP BY t.book_id,t.revision,r.request_id,r.fingerprint ORDER BY t.revision
    """), dict(book=book, after=after, through=through)).mappings().all()


def projections(db, book):
    balances = {(u, a): v for u, a, v in db.execute(text("""
        SELECT commodity,account,balance FROM ledger_balances WHERE book_id=:book
    """), dict(book=book))}
    holds = {key: (u, v) for key, u, v in db.execute(text("""
        SELECT id,commodity,remaining FROM ledger_reservations WHERE book_id=:book
    """), dict(book=book))}
    return balances, holds


def append(db, book, actor, state, entry, fingerprint):
    cmd = entry.command
    args = dict(book=book, revision=len(state.entries), kind=cmd.kind, key=cmd.key,
                actor=actor, tick=cmd.tick, payload=cmd.model_dump_json(),
                target=getattr(cmd, "target", None), count=len(entry.legs), fingerprint=fingerprint,
                price=Decimal(cmd.price) if hasattr(cmd, "price") else None)
    db.execute(text("""
        INSERT INTO ledger_transactions(book_id,revision,kind,tick,price_inr,actor_id,command,reversal_of,leg_count)
        VALUES (:book,:revision,:kind,:tick,:price,:actor,CAST(:payload AS jsonb),:target,:count)
    """), args)
    db.execute(text("""
        INSERT INTO ledger_receipts(book_id,request_id,revision,fingerprint)
        VALUES (:book,:key,:revision,:fingerprint)
    """), args)
    rows = [dict(book=book, revision=len(state.entries), unit=u, account=a, places=getattr(state,"places",places)(u),
                 delta=v, balance=state.balances[u, a]) for (u, a), v in sorted(entry.legs.items())]
    db.execute(text("""
        INSERT INTO ledger_accounts(book_id,account,commodity,places)
        VALUES (:book,:account,:unit,:places) ON CONFLICT DO NOTHING
    """), rows)
    db.execute(text("""
        INSERT INTO ledger_postings(book_id,revision,account,commodity,places,amount)
        VALUES (:book,:revision,:account,:unit,:places,:delta)
    """), rows)
    db.execute(text("""
        INSERT INTO ledger_balances(book_id,account,commodity,places,balance)
        VALUES (:book,:account,:unit,:places,:balance)
        ON CONFLICT(book_id,account,commodity) DO UPDATE SET balance=excluded.balance
    """), rows)
    if entry.hold:
        unit, remaining = state.holds[entry.hold]
        db.execute(text("""
            INSERT INTO ledger_reservations(book_id,id,commodity,places,remaining)
            VALUES (:book,:id,:unit,:places,:value)
            ON CONFLICT(book_id,id) DO UPDATE SET remaining=excluded.remaining
        """), dict(book=book, id=entry.hold, unit=unit, places=places(unit), value=remaining))
    if not db.scalar(text("""
        UPDATE ledger_books SET revision=:revision WHERE id=:book AND revision=:revision-1 RETURNING id
    """), args):
        raise RuntimeError("Ledger revision changed under lock")


def reconciliation(db, book, key, actor, revision, result):
    return db.execute(text("""
        INSERT INTO ledger_reconciliations(book_id,request_id,actor_id,revision,matched,details)
        VALUES (:book,:key,:actor,:revision,:matched,
                jsonb_build_object('balances',CAST(:balances AS boolean),'holds',CAST(:holds AS boolean)))
        ON CONFLICT DO NOTHING RETURNING revision,matched,details
    """), dict(book=book, key=key, actor=actor, revision=revision, matched=all(result.values()),
               **result)).mappings().first()


def report(db, book, key):
    return db.execute(text("""
        SELECT revision,matched,details FROM ledger_reconciliations WHERE book_id=:book AND request_id=:key
    """), dict(book=book, key=key)).mappings().first()


def practice(db, owner, market):
    return db.execute(text("""
        SELECT id,version,market FROM practice_books
        WHERE owner_digest=:owner AND market=:market FOR UPDATE
    """), dict(owner=owner, market=market)).mappings().first()
