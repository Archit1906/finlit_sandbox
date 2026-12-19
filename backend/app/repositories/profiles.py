import json

from sqlalchemy import text


def serialize(db, user):
    # Contend only with this user's other profile mutations and profile-based starts.
    db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key,0))"),
               {"key": "profiles:" + str(user)})


def records(db, user, profile=None):
    return [
        dict(row) for row in db.execute(text("""
            SELECT p.id,p.state,p.active,p.version,p.created_at,p.updated_at,
                   v.payload->'setup' AS setup,v.payload->'plan' AS plan,
                   (EXISTS(SELECT 1 FROM life_profile_inputs i WHERE i.profile_id=p.id)
                    OR EXISTS(SELECT 1 FROM wallets w WHERE w.profile_id=p.id)
                    OR EXISTS(SELECT 1 FROM simulation_sessions s WHERE s.profile_id=p.id)) AS used
            FROM financial_profiles p JOIN financial_profile_versions v
              ON v.profile_id=p.id AND v.version=p.version
            WHERE p.user_id=:user AND p.state!='deleted'
              AND (CAST(:profile AS uuid) IS NULL OR p.id=:profile)
            ORDER BY p.created_at DESC,p.id
        """), dict(user=user, profile=profile)).mappings()
    ]


def history(db, user, profile):
    return db.execute(text("""
        SELECT v.version,v.created_at,v.payload->'setup' AS setup,v.payload->'plan' AS plan
        FROM financial_profile_versions v JOIN financial_profiles p ON p.id=v.profile_id
        WHERE p.user_id=:user AND p.id=:profile AND p.state!='deleted'
        ORDER BY v.version DESC
    """), dict(user=user, profile=profile)).mappings().all()


def receipt(db, user, key):
    return db.execute(text("""
        SELECT profile_id AS id,version,fingerprint FROM profile_requests
        WHERE user_id=:user AND request_id=:key
    """), dict(user=user, key=key)).mappings().first()


def record(db, user, key, fingerprint, profile, version):
    db.execute(text("""
        INSERT INTO profile_requests(user_id,request_id,fingerprint,profile_id,version)
        VALUES (:user,:key,:fingerprint,:profile,:version)
    """), dict(user=user, key=key, fingerprint=fingerprint, profile=profile, version=version))


def create(db, user):
    return db.scalar(text("INSERT INTO financial_profiles(user_id) VALUES(:user) RETURNING id"),
                     dict(user=user))


def append(db, profile, version, setup, plan):
    db.execute(text("""
        INSERT INTO financial_profile_versions(profile_id,version,payload)
        VALUES (:profile,:version,CAST(:payload AS jsonb))
    """), dict(profile=profile, version=version, payload=json.dumps(dict(setup=setup, plan=plan))))


def update(db, user, profile, version, state, active):
    if active:
        db.execute(text("""
            UPDATE financial_profiles SET active=false,updated_at=clock_timestamp()
            WHERE user_id=:user AND active AND id!=:profile
        """), dict(user=user, profile=profile))
    db.execute(text("""
        UPDATE financial_profiles SET version=:version,state=:state,active=:active,
            updated_at=clock_timestamp() WHERE id=:profile AND user_id=:user
    """), dict(user=user, profile=profile, version=version, state=state, active=active))


def pin(db, run, profile, version):
    db.execute(text("""
        INSERT INTO life_profile_inputs(run_id,profile_id,version) VALUES (:run,:profile,:version)
    """), dict(run=run, profile=profile, version=version))


def inherit(db, parent, child):
    db.execute(text("""
        INSERT INTO life_profile_inputs(run_id,profile_id,version)
        SELECT :child,profile_id,version FROM life_profile_inputs WHERE run_id=:parent
    """), dict(child=child, parent=parent))


def frozen(db, run):
    # Call after verifying run ownership, including for a replay branch.
    return db.execute(text("""
        SELECT i.profile_id,i.version,v.payload->'setup' AS setup,v.payload->'plan' AS plan
        FROM life_profile_inputs i JOIN financial_profile_versions v USING(profile_id,version)
        WHERE i.run_id=:run
    """), dict(run=run)).mappings().first()
