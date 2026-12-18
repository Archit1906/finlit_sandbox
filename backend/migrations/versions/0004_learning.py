"""Guest learning attempts are independent of financial journals."""
from alembic import op

revision = "0004_learning"
down_revision = "0003_branches"


def upgrade():
    op.execute("""
        CREATE TABLE learning_attempts (
            sequence bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            owner_digest char(64) NOT NULL,
            request_id uuid NOT NULL,
            version text NOT NULL,
            question text NOT NULL,
            choice integer NOT NULL CHECK (choice >= 0),
            correct boolean NOT NULL,
            UNIQUE(owner_digest, request_id)
        )
    """)
    op.execute("CREATE INDEX learning_history ON learning_attempts(owner_digest,version,sequence)")


def downgrade():
    op.drop_table("learning_attempts")
