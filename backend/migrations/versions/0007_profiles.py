"""Account profiles, append-only versions and pinned life inputs."""
from alembic import op

revision = "0007_profiles"
down_revision = "0006_passwordless"


def upgrade():
    op.execute("""
        CREATE TABLE financial_profiles (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id uuid NOT NULL REFERENCES app_users,
            version integer NOT NULL DEFAULT 1 CHECK (version > 0),
            state text NOT NULL DEFAULT 'available' CHECK (state IN ('available','archived','deleted')),
            active boolean NOT NULL DEFAULT false CHECK (NOT active OR state='available'),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE(user_id,id)
        )
    """)
    op.execute("CREATE UNIQUE INDEX active_profile ON financial_profiles(user_id) WHERE active")
    op.execute("""
        CREATE TABLE financial_profile_versions (
            profile_id uuid NOT NULL REFERENCES financial_profiles,
            version integer NOT NULL CHECK (version > 0),
            payload jsonb NOT NULL CHECK (jsonb_typeof(payload)='object'),
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY(profile_id,version)
        )
    """)
    op.execute("""
        ALTER TABLE financial_profiles ADD CONSTRAINT profile_head
        FOREIGN KEY(id,version) REFERENCES financial_profile_versions(profile_id,version)
        DEFERRABLE INITIALLY DEFERRED
    """)
    op.execute("""
        CREATE TABLE profile_requests (
            user_id uuid NOT NULL,
            request_id uuid NOT NULL,
            fingerprint char(64) NOT NULL,
            profile_id uuid NOT NULL,
            version integer NOT NULL,
            PRIMARY KEY(user_id,request_id),
            FOREIGN KEY(user_id,profile_id) REFERENCES financial_profiles(user_id,id),
            FOREIGN KEY(profile_id,version) REFERENCES financial_profile_versions(profile_id,version)
        )
    """)
    op.execute("""
        CREATE TABLE life_profile_inputs (
            run_id uuid PRIMARY KEY REFERENCES life_runs,
            profile_id uuid NOT NULL,
            version integer NOT NULL,
            FOREIGN KEY(profile_id,version) REFERENCES financial_profile_versions(profile_id,version)
        )
    """)
    op.execute("CREATE INDEX profile_usage ON life_profile_inputs(profile_id,version)")
    op.execute("""
        CREATE FUNCTION reject_profile_rewrite() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Frozen profile records cannot be rewritten';
        END;
        $$
    """)
    for table in ("financial_profile_versions", "life_profile_inputs", "profile_requests"):
        op.execute(f"""
            CREATE TRIGGER immutable_profile BEFORE UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION reject_profile_rewrite()
        """)


def downgrade():
    raise RuntimeError("Preserve simulation provenance pending a reviewed rollback plan.")
