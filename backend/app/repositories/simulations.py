"""Append-only state revisions. Callers serialize commands before checking receipts."""
import json

from sqlalchemy import text

HEADER = """
    SELECT s.*,v.payload->'setup' AS setup,v.payload->'plan' AS plan,b.purpose
    FROM simulation_sessions s
    JOIN financial_profile_versions v ON (v.profile_id,v.version)=(s.profile_id,s.profile_version)
    JOIN ledger_books b ON b.id=s.book_id
"""


def create(db, values):
    db.execute(text("""
        INSERT INTO simulation_sessions(id,user_id,owner_digest,book_id,profile_id,profile_version,
            simulation_type,start_date,versions,seed,parent_id,fork_checkpoint,original_decision,
            original_choice,alternative)
        VALUES (:id,:user_id,:owner_digest,:book_id,:profile_id,:profile_version,
            'financial_life',:start_date,CAST(:versions AS jsonb),:seed,:parent_id,:fork_checkpoint,
            :original_decision,:original_choice,:alternative)
    """), dict(values, versions=json.dumps(values["versions"])))


def owned(db, user, owner, simulation):
    return db.execute(text(HEADER + """
        WHERE s.user_id=:user AND s.owner_digest=:owner AND s.id=:id FOR UPDATE OF s
    """), dict(user=user, owner=owner, id=simulation)).mappings().first()


def library(db, user, owner, before, limit):
    return db.execute(text("""
        SELECT h.*,last.revision,last.snapshot->>'state' AS state,
               last.snapshot->>'current_date' AS current_date,last.recorded_at AS updated_at
        FROM (""" + HEADER + """
            WHERE s.user_id=:user AND s.owner_digest=:owner AND
                (CAST(:before AS uuid) IS NULL OR (s.created_at,s.id) < (
                    SELECT created_at,id FROM simulation_sessions
                    WHERE id=:before AND user_id=:user AND owner_digest=:owner))
            ORDER BY s.created_at DESC,s.id DESC LIMIT :limit
        ) h JOIN LATERAL (
            SELECT revision,snapshot,recorded_at FROM simulation_checkpoints
            WHERE simulation_id=h.id ORDER BY revision DESC LIMIT 1
        ) last ON true ORDER BY h.created_at DESC,h.id DESC
    """), dict(user=user, owner=owner, before=before, limit=limit)).mappings().all()


def prior(db, user, key):
    return db.execute(text("""
        SELECT c.simulation_id AS id,c.command,c.revision,s.parent_id,s.owner_digest
        FROM simulation_checkpoints c JOIN simulation_sessions s ON s.id=c.simulation_id
        WHERE c.user_id=:user AND c.request_id=:key
    """), dict(user=user, key=key)).mappings().first()


def history(db, simulation, through=None):
    return db.execute(text("""
        SELECT revision,command,snapshot,digest,request_id,recorded_at FROM simulation_checkpoints
        WHERE simulation_id=:id AND revision<=coalesce(CAST(:end AS bigint),9223372036854775807)
        ORDER BY revision
    """), dict(id=simulation, end=through)).mappings().all()


def append(db, header, command, snapshot, digest):
    db.execute(text("""
        INSERT INTO simulation_checkpoints(simulation_id,user_id,revision,request_id,command,snapshot,digest)
        VALUES (:id,:user,:revision,:key,CAST(:cmd AS jsonb),CAST(:snapshot AS jsonb),:digest)
    """), dict(id=header["id"], user=header["user_id"], revision=snapshot["revision"], key=command.key,
               cmd=command.model_dump_json(), snapshot=json.dumps(snapshot), digest=digest))
    return dict(id=header["id"], revision=snapshot["revision"])
