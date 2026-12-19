"""Account metadata only. The financial ledger owns all monetary values."""
from sqlalchemy import text


def directory(db, user, owner, book=None):
    return db.execute(text("""
        SELECT w.book_id,w.profile_id,w.profile_version,b.revision,
            (SELECT max(version) FROM wallet_requests r WHERE r.book_id=w.book_id) AS version
        FROM wallets w JOIN ledger_books b ON b.id=w.book_id
        WHERE w.user_id=:user AND b.owner_digest=:owner AND b.purpose='life'
            AND (CAST(:book AS uuid) IS NULL OR w.book_id=:book)
        ORDER BY w.created_at,w.book_id
    """), dict(user=user, owner=owner, book=book)).mappings().all()


def linked(db, profile):
    return db.scalar(text("SELECT book_id FROM wallets WHERE profile_id=:profile"), dict(profile=profile))


def pin(db, user, book, command):
    db.execute(text("""
        INSERT INTO wallets(user_id,book_id,profile_id,profile_version)
        VALUES (:user,:book,:profile_id,:profile_version)
    """), dict(command.model_dump(), user=user, book=book))


def accounts(db, book):
    return db.execute(text("""
        SELECT id,kind,selected,archived FROM wallet_accounts
        WHERE book_id=:book ORDER BY kind
    """), dict(book=book)).mappings().all()


def create(db, book, kind):
    db.execute(text("""
        INSERT INTO wallet_accounts(book_id,kind,selected) VALUES (:book,:kind,:selected)
    """), dict(book=book, kind=kind, selected=kind == "bank"))


def select(db, book, kind):
    db.execute(text("UPDATE wallet_accounts SET selected=false WHERE book_id=:book AND selected"), dict(book=book))
    db.execute(text("""
        UPDATE wallet_accounts SET selected=true WHERE book_id=:book AND kind=:kind AND NOT archived
    """), dict(book=book, kind=kind))


def archive(db, book, account, archived):
    db.execute(text("""
        UPDATE wallet_accounts SET archived=:archived WHERE book_id=:book AND id=:id
    """), dict(book=book, id=account, archived=archived))


def prior(db, user, key):
    return db.execute(text("""
        SELECT book_id,version,revision,command FROM wallet_requests
        WHERE user_id=:user AND request_id=:key
    """), dict(user=user, key=key)).mappings().first()


def record(db, user, command, book, version, revision):
    db.execute(text("""
        INSERT INTO wallet_requests(user_id,request_id,book_id,version,revision,command)
        VALUES (:user,:key,:book,:version,:revision,CAST(:command AS jsonb))
    """), dict(user=user, key=command.key, book=book, version=version, revision=revision,
               command=command.model_dump_json()))
    return dict(book_id=book, version=version, revision=revision)
