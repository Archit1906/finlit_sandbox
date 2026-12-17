"""Call inside a single transaction after deriving the guest digest."""
import json
from uuid import uuid4

from sqlalchemy import text


def lock(db, owner, market, version):
    db.execute(text("""
        INSERT INTO practice_books(id,owner_digest,market,version)
        VALUES (:id,:owner,:market,:version)
        ON CONFLICT (owner_digest,market) DO NOTHING
    """), dict(id=uuid4(), owner=owner, market=market, version=version))
    return db.execute(text("""
        SELECT id,version FROM practice_books
        WHERE owner_digest=:owner AND market=:market FOR UPDATE
    """), dict(owner=owner, market=market)).mappings().one()


def history(db, book):
    return db.execute(text("""
        SELECT revision, command_id, command, postings FROM practice_events
        WHERE book_id=:id ORDER BY revision
    """), dict(id=book)).mappings().all()


def append(db, book, revision, key, command, postings):
    db.execute(text("""
        INSERT INTO practice_events(book_id,revision,command_id,command,postings)
        VALUES (:book,:revision,:key,CAST(:command AS jsonb),CAST(:postings AS jsonb))
    """), dict(book=book, revision=revision, key=key,
               command=json.dumps(command), postings=json.dumps(postings)))
