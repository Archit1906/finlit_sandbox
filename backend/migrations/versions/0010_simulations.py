"""Immutable account timelines alongside the original medical journals."""
from alembic import op

revision = "0010_simulations"
down_revision = "0009_wallets"


def upgrade():
    op.execute("""
        CREATE TABLE simulation_sessions (
            id uuid PRIMARY KEY,
            user_id uuid NOT NULL,
            owner_digest char(64) NOT NULL,
            book_id uuid NOT NULL UNIQUE,
            profile_id uuid NOT NULL,
            profile_version integer NOT NULL,
            simulation_type text NOT NULL CHECK (simulation_type='financial_life'),
            start_date date NOT NULL,
            versions jsonb NOT NULL CHECK (jsonb_typeof(versions)='object'),
            seed char(32) NOT NULL CHECK (seed ~ '^[0-9a-f]{32}$'),
            parent_id uuid,
            fork_checkpoint bigint,
            original_decision uuid,
            original_choice text,
            alternative text,
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            UNIQUE(user_id,id),
            UNIQUE(user_id,owner_digest,id),
            FOREIGN KEY(user_id,profile_id) REFERENCES financial_profiles(user_id,id),
            FOREIGN KEY(profile_id,profile_version) REFERENCES financial_profile_versions(profile_id,version),
            FOREIGN KEY(owner_digest,book_id) REFERENCES ledger_books(owner_digest,id),
            FOREIGN KEY(user_id,owner_digest,parent_id) REFERENCES simulation_sessions(user_id,owner_digest,id),
            CHECK (id<>parent_id AND original_choice<>alternative),
            CHECK (num_nonnulls(parent_id,fork_checkpoint,original_decision,original_choice,alternative) IN (0,5))
        )
    """)
    op.execute("""
        CREATE INDEX simulation_library ON simulation_sessions(user_id,owner_digest,created_at DESC,id DESC)
    """)
    op.execute("""
        CREATE INDEX simulation_profile_usage ON simulation_sessions(profile_id)
    """)
    op.execute("""
        CREATE TABLE simulation_checkpoints (
            simulation_id uuid NOT NULL,
            user_id uuid NOT NULL,
            revision bigint NOT NULL CHECK (revision>=0),
            request_id uuid NOT NULL,
            command jsonb NOT NULL CHECK (jsonb_typeof(command)='object'),
            snapshot jsonb NOT NULL CHECK (jsonb_typeof(snapshot)='object'),
            digest char(64) NOT NULL,
            recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            PRIMARY KEY(simulation_id,revision),
            UNIQUE(user_id,request_id),
            FOREIGN KEY(user_id,simulation_id) REFERENCES simulation_sessions(user_id,id),
            CHECK ((snapshot->>'revision')::bigint=revision),
            CHECK (snapshot->>'state' IN ('created','ready','running','paused',
                                           'decision_required','completed','archived'))
        )
    """)
    op.execute("""
        ALTER TABLE simulation_sessions ADD CONSTRAINT simulation_fork_checkpoint
        FOREIGN KEY(parent_id,fork_checkpoint) REFERENCES simulation_checkpoints(simulation_id,revision)
    """)
    for table in ("simulation_sessions", "simulation_checkpoints"):
        op.execute(f"""
            CREATE TRIGGER immutable_simulation BEFORE UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION immutable_ledger_row()
        """)


def downgrade():
    raise RuntimeError("Retain saved sessions and checkpoints pending reviewed restore.")
