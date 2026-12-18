from sqlalchemy import text


def session(db, digest):
    return db.execute(text("""
        SELECT u.id AS user_id,u.display_name,u.verified_email,u.role,s.id AS session_id,s.expires_at
        FROM app_sessions s JOIN app_users u ON u.id=s.user_id
        WHERE s.digest=:digest AND s.revoked_at IS NULL AND s.expires_at>clock_timestamp()
          AND u.status='active' FOR SHARE OF u,s
    """), dict(digest=digest)).mappings().first()


def lock_guest(db, domain, owner):
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
               dict(key=domain + owner))
    return db.execute(text("""
        SELECT id,user_id FROM account_contexts WHERE domain=:domain AND owner_digest=:owner
    """), dict(domain=domain, owner=owner)).mappings().first()


def has_records(db, domain, owner):
    table = {"life": "life_runs", "practice": "practice_books", "learning": "learning_attempts"}[domain]
    return db.scalar(text(f"SELECT EXISTS(SELECT 1 FROM {table} WHERE owner_digest=:owner)"),
                     dict(owner=owner))


def contexts(db, actor):
    return db.execute(text("""
        SELECT c.id,c.domain,c.created_at,c.claimed_from IS NOT NULL AS claimed,
               COALESCE(sc.context_id=c.id,c.claimed_from IS NULL) AS selected
        FROM account_contexts c LEFT JOIN session_contexts sc
          ON sc.user_id=c.user_id AND sc.domain=c.domain AND sc.session_id=:session_id
        WHERE c.user_id=:user_id ORDER BY c.created_at,c.domain
    """), actor).mappings().all()


def personal(db, actor, domain, owner):
    db.execute(text("""
        INSERT INTO account_contexts(user_id,domain,owner_digest)
        VALUES (:user_id,:domain,:owner) ON CONFLICT (user_id,domain)
        WHERE claimed_from IS NULL DO NOTHING
    """), dict(actor, domain=domain, owner=owner))


def selected(db, actor, domain):
    return db.scalar(text("""
        SELECT c.owner_digest FROM account_contexts c LEFT JOIN session_contexts sc
          ON sc.user_id=c.user_id AND sc.domain=c.domain AND sc.session_id=:session_id
        WHERE c.user_id=:user_id AND c.domain=:domain
          AND COALESCE(sc.context_id=c.id,c.claimed_from IS NULL)
    """), dict(actor, domain=domain))


def claim(db, actor, domain, owner):
    return db.scalar(text("""
        INSERT INTO account_contexts(user_id,domain,owner_digest,claimed_from)
        VALUES (:user_id,:domain,:owner,:session_id) RETURNING id
    """), dict(actor, domain=domain, owner=owner))


def select_context(db, actor, context):
    return db.scalar(text("""
        INSERT INTO session_contexts(session_id,user_id,domain,context_id)
        SELECT :session_id,user_id,domain,id FROM account_contexts WHERE user_id=:user_id AND id=:id
        ON CONFLICT(session_id,domain) DO UPDATE SET context_id=excluded.context_id
        RETURNING context_id
    """), dict(actor, id=context))


def save_draft(db, actor, fingerprint, payload):
    args = dict(actor, fingerprint=fingerprint, payload=payload)
    db.execute(text("""
        INSERT INTO profile_drafts(user_id,session_id,fingerprint,payload)
        VALUES (:user_id,:session_id,:fingerprint,CAST(:payload AS jsonb)) ON CONFLICT DO NOTHING
    """), args)
    return db.scalar(text("""
        SELECT id FROM profile_drafts WHERE user_id=:user_id AND fingerprint=:fingerprint
    """), args)


def drafts(db, actor):
    return db.execute(text("""
        SELECT id,payload,copied_at FROM profile_drafts WHERE user_id=:user_id ORDER BY copied_at
    """), actor).mappings().all()


def revoke(db, digest, everywhere):
    db.execute(text("""
        UPDATE app_sessions SET revoked_at=now() WHERE revoked_at IS NULL AND
        (digest=:digest OR (:everywhere AND user_id=(
            SELECT user_id FROM app_sessions WHERE digest=:digest
            AND revoked_at IS NULL AND expires_at>now()
        )))
    """), dict(digest=digest, everywhere=everywhere))
