import json
from sqlalchemy import text


def create(db, owner, run_id, name, version):
    return db.execute(text("""
        INSERT INTO life_runs(id,owner_digest,name,version)
        VALUES (:id,:owner,:name,:version) ON CONFLICT DO NOTHING RETURNING id
    """), dict(id=run_id, owner=owner, name=name, version=version)).scalar()


def owned(db, owner, run_id):
    return db.execute(text("""
        SELECT id,name,version FROM life_runs
        WHERE owner_digest=:owner AND id=:id FOR UPDATE
    """), dict(owner=owner, id=run_id)).mappings().first()


def runs(db, owner):
    return db.execute(text("""
        SELECT id,name FROM life_runs WHERE owner_digest=:owner ORDER BY created_at DESC
    """), dict(owner=owner)).mappings().all()


def library(db, owner, version):
    # One statement keeps the journal and branch labels on the same snapshot.
    return db.execute(text("""
        SELECT r.id, r.name, b.child IS NOT NULL AS branch, e.action, e.postings
        FROM life_runs r JOIN life_entries e ON e.run_id=r.id
        LEFT JOIN life_branches b ON b.child=r.id
        WHERE r.owner_digest=:owner AND r.version=:version
        ORDER BY r.created_at DESC, r.id, e.revision
    """), dict(owner=owner, version=version)).mappings()


def entries(db, run_id):
    return db.execute(text("""
        SELECT revision,request_id,action,postings FROM life_entries
        WHERE run_id=:id ORDER BY revision
    """), dict(id=run_id)).mappings().all()


def append(db, run_id, revision, key, action, postings):
    db.execute(text("""
        INSERT INTO life_entries(run_id,revision,request_id,action,postings)
        VALUES (:id,:revision,:key,:action,CAST(:postings AS jsonb))
    """), dict(id=run_id, revision=revision, key=key, action=action,
               postings=json.dumps(postings)))


def link(db, child, parent, revision, fork, choice):
    db.execute(text("""
        INSERT INTO life_branches(child,parent,source_revision,fork_revision,choice)
        VALUES (:child,:parent,:revision,:fork,:choice)
    """), dict(child=child, parent=parent, revision=revision, fork=fork, choice=choice))


def branch(db, child, owner):
    return db.execute(text("""
        SELECT b.* FROM life_branches b JOIN life_runs r ON r.id=b.child
        WHERE b.child=:child AND r.owner_digest=:owner
    """), dict(child=child, owner=owner)).mappings().first()


def branches(db, parent, owner):
    return [dict(row) for row in db.execute(text("""
        SELECT b.child,b.choice,b.source_revision FROM life_branches b
        JOIN life_runs r ON r.id=b.child
        WHERE b.parent=:parent AND r.owner_digest=:owner ORDER BY r.created_at
    """), dict(parent=parent, owner=owner)).mappings()]


def decisions(db, owner, version):
    return [dict(row) for row in db.execute(text("""
        SELECT r.id,r.name,e.action,e.revision FROM life_runs r
        JOIN life_entries e ON r.id=e.run_id
        LEFT JOIN life_branches b ON r.id=b.child
        WHERE r.owner_digest=:owner AND r.version=:version AND b.child IS NULL
        AND e.action IN ('savings','sale','credit','loan')
        ORDER BY r.created_at DESC,r.id
    """), dict(owner=owner, version=version)).mappings()]
