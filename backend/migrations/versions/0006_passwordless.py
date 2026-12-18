"""Single-use passwordless tokens and explicit draft copies."""
from alembic import op

revision = "0006_passwordless"
down_revision = "0005_identity"


def upgrade():
    op.execute("""
        CREATE TABLE email_challenges (
            identifier varchar(320) NOT NULL,
            token char(64) PRIMARY KEY,
            expires timestamptz NOT NULL
        )
    """)
    op.execute("""
        CREATE TABLE profile_drafts (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            user_id uuid NOT NULL REFERENCES app_users,
            session_id uuid NOT NULL,
            fingerprint char(64) NOT NULL,
            payload jsonb NOT NULL,
            copied_at timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY(session_id,user_id) REFERENCES app_sessions(id,user_id),
            UNIQUE(user_id,fingerprint)
        )
    """)


def downgrade():
    raise RuntimeError("Retain draft evidence pending an approved retention plan.")
