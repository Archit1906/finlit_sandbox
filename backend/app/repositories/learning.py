from sqlalchemy import text


def progress(db, owner, version):
    rows = db.execute(text("""
        SELECT question, count(*) AS attempts, bool_or(correct) AS complete,
               count(*) FILTER (WHERE NOT correct) AS mistakes,
               (array_agg(correct ORDER BY sequence))[1] AS first
        FROM learning_attempts WHERE owner_digest=:owner AND version=:version
        GROUP BY question
    """), dict(owner=owner, version=version)).mappings()
    return {row["question"]: dict(row) for row in rows}


def record(db, owner, command, correct):
    values = dict(owner=owner, correct=correct, **command.model_dump())
    # Serialize first-attempt ordering and retries within a guest's learning book.
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:owner, 0))"), values)
    db.execute(text("""
        INSERT INTO learning_attempts(owner_digest,request_id,version,question,choice,correct)
        VALUES (:owner,:request_id,:version,:question,:choice,:correct)
        ON CONFLICT (owner_digest,request_id) DO NOTHING
    """), values)
    return db.execute(text("""
        SELECT version,question,choice FROM learning_attempts
        WHERE owner_digest=:owner AND request_id=:request_id
    """), values).one()
