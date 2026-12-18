"""Add identity and ownership links without rewriting guest journals."""
from alembic import op

revision = "0005_identity"
down_revision = "0004_learning"


def upgrade():
    op.execute("""
        CREATE TABLE app_users (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            display_name varchar(100) NOT NULL,
            verified_email varchar(320),
            status text NOT NULL DEFAULT 'active' CHECK (status IN ('active','disabled')),
            role text NOT NULL DEFAULT 'student' CHECK (role IN ('student','faculty','admin')),
            created_at timestamptz NOT NULL DEFAULT now(),
            updated_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("""
        CREATE TABLE user_identities (
            provider text NOT NULL,
            subject text NOT NULL,
            user_id uuid NOT NULL REFERENCES app_users,
            created_at timestamptz NOT NULL DEFAULT now(),
            PRIMARY KEY(provider,subject)
        )
    """)
    op.execute("""
        CREATE TABLE app_sessions (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id uuid NOT NULL REFERENCES app_users,
            digest char(64) NOT NULL UNIQUE,
            created_at timestamptz NOT NULL DEFAULT now(),
            expires_at timestamptz NOT NULL,
            revoked_at timestamptz,
            UNIQUE(id,user_id)
        )
    """)
    op.execute("CREATE INDEX sessions_by_user ON app_sessions(user_id)")
    op.execute("""
        CREATE TABLE account_contexts (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id uuid NOT NULL REFERENCES app_users,
            domain text NOT NULL CHECK (domain IN ('life','practice','learning')),
            owner_digest char(64) NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            claimed_from uuid,
            FOREIGN KEY(claimed_from,user_id) REFERENCES app_sessions(id,user_id),
            UNIQUE(domain,owner_digest),
            UNIQUE(id,user_id,domain)
        )
    """)
    op.execute("""
        CREATE UNIQUE INDEX personal_context ON account_contexts(user_id,domain)
        WHERE claimed_from IS NULL
    """)
    op.execute("""
        CREATE TABLE session_contexts (
            session_id uuid NOT NULL,
            user_id uuid NOT NULL,
            domain text NOT NULL,
            context_id uuid NOT NULL,
            PRIMARY KEY(session_id,domain),
            FOREIGN KEY(session_id,user_id) REFERENCES app_sessions(id,user_id),
            FOREIGN KEY(context_id,user_id,domain) REFERENCES account_contexts(id,user_id,domain)
        )
    """)
    op.execute("""
        CREATE TABLE auth_limits (
            bucket char(64) PRIMARY KEY,
            until_at timestamptz NOT NULL,
            hits integer NOT NULL
        )
    """)


def downgrade():
    # Removing ownership links would silently restore old guest credentials.
    raise RuntimeError("Identity rollback requires a reviewed restore and retention plan.")
