"""Phase 4 rehearsal. Requires a disposable local test cluster and guest Git history."""
import io
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import uuid
import zipfile

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

ROOT = Path(__file__).resolve().parents[1]
GUEST = "eb429a3"
SEED = """
from test_life import TestClient, Settings, create_app, start, move, uuid4
from test_markets import command, stocks, crypto
import os
with TestClient(create_app(Settings(_env_file=None, environment="test",
                                    database_url=os.environ["FINLIT_DATABASE_URL"])),
                headers={"origin":"http://127.0.0.1:3000"}) as c:
    life = "/api/v1/life"
    c.get(life).raise_for_status()
    run = life+"/"+str(uuid4())
    c.post(run,json=start).raise_for_status()
    for i,a in enumerate(["advance","advance","loan"]):
        c.post(run,json=move(a,i)).raise_for_status()
    c.post(run+"/insights",json=dict(key=str(uuid4()),revision=3,choice="savings")).raise_for_status()
    for path,cmd in [(stocks,command()),(crypto,command(symbol="BTC-INR",quantity="0.001"))]:
        c.get(path).raise_for_status()
        c.post(path,json=cmd).raise_for_status()
    version=c.get("/api/v1/education/catalog").json()["version"]
    c.post("/api/v1/education/answer",json=dict(version=version,question="upi",choice=1,
                                             request_id=str(uuid4()))).raise_for_status()
"""


def measure(db):
    result = {}
    for table in ("life_runs", "life_entries", "life_branches", "learning_attempts",
                  "practice_books", "practice_events"):
        rows = db.execute(sql.SQL("SELECT to_jsonb(t)::text FROM {} t ORDER BY 1")
                          .format(sql.Identifier(table))).fetchall()
        assert rows, table
        result[table] = rows
    return result


def catalog(db):
    indexes = db.execute("""SELECT indexdef FROM pg_indexes WHERE schemaname='public'
                            ORDER BY indexdef""").fetchall()
    constraints = db.execute("""SELECT conrelid::regclass::text, pg_get_constraintdef(oid)
        FROM pg_constraint WHERE connamespace='public'::regnamespace ORDER BY 1,2""").fetchall()
    assert not db.execute("SELECT 1 FROM pg_index WHERE NOT indisvalid").fetchall()
    assert not db.execute("SELECT 1 FROM pg_constraint WHERE NOT convalidated").fetchall()
    return indexes, constraints


def main():
    url = make_url(os.environ["FINLIT_TEST_DATABASE_URL"])
    if (url.host not in {"localhost", "127.0.0.1"} or url.port in (None, 5432)
            or url.query or not __debug__):
        raise SystemExit("Use a disposable loopback cluster on a dedicated port and enable assertions")
    opts = dict(host=url.host, port=url.port, user=url.username, password=url.password)
    env = {**os.environ, "PGHOST": url.host, "PGPORT": str(url.port), "PGUSER": url.username,
           "PGPASSWORD": url.password or "", "FINLIT_ENVIRONMENT": "test", "FINLIT_AUTH_ENABLED": "false"}
    prefix = "audit_" + uuid.uuid4().hex
    fresh, old, restored = [prefix + suffix for suffix in ("_new", "_old", "_restore")]
    created = []

    def migrate(name, revision="head", fail=False):
        assert name in created
        env["FINLIT_DATABASE_URL"] = url.set(database=name).render_as_string(hide_password=False)
        result = subprocess.run([sys.executable, "-m", "alembic", "-c", "backend/alembic.ini",
                                 "upgrade", revision], env=env, cwd=ROOT, capture_output=True)
        if fail:
            assert result.returncode and b"DuplicateTable" in result.stderr
        else:
            result.check_returncode()

    with psycopg.connect(**opts, dbname=url.database, autocommit=True) as admin, tempfile.TemporaryDirectory() as tmp:
        try:
            for name in (fresh, old, restored):
                admin.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
                created.append(name)
            migrate(fresh)
            with psycopg.connect(**opts, dbname=fresh) as db:
                schema = catalog(db)
                print("Fresh indexes and constraints", *map(len, schema))
            migrate(old, "0004_learning")
            archive = subprocess.check_output(["git", "archive", "--format=zip", GUEST, "backend"], cwd=ROOT)
            zipfile.ZipFile(io.BytesIO(archive)).extractall(tmp)
            backend = Path(tmp) / "backend"
            subprocess.run([sys.executable, "-c", SEED], cwd=tmp, check=True,
                           env={**env, "PYTHONPATH": os.pathsep.join(map(str, (backend, backend/"tests")))})
            with psycopg.connect(**opts, dbname=old, autocommit=True) as db:
                baseline = measure(db)
                print("Guest rows", {k: len(v) for k,v in baseline.items()})
                db.execute("CREATE TABLE simulation_sessions (dummy int)")
                migrate(old, fail=True)
                assert db.execute("SELECT version_num FROM alembic_version").fetchone()[0] == "0004_learning"
                assert measure(db) == baseline
                db.execute("DROP TABLE simulation_sessions")
                migrate(old)
                migrate(old)
                assert measure(db) == baseline and catalog(db) == schema
            backup = str(Path(tmp)/"audit.dump")
            subprocess.run(["pg_dump", "-Fc", "-f", backup, old], env=env, check=True)
            subprocess.run(["pg_restore", "--exit-on-error", "--single-transaction", "-d", restored, backup],
                           env=env, check=True)
            with psycopg.connect(**opts, dbname=restored) as db:
                assert measure(db) == baseline and catalog(db) == schema
                print("Restored", db.execute("SELECT version_num FROM alembic_version").fetchone()[0])
        finally:
            for name in created:
                admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))


if __name__ == "__main__":
    main()
