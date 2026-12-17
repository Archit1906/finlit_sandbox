"""Guest-owned life exercises with immutable command receipts."""
from alembic import op

revision = "0001_life"
down_revision = None


def upgrade():
    op.execute("""
        CREATE TABLE life_runs (
            id uuid PRIMARY KEY,
            owner_digest char(64) NOT NULL,
            name varchar(48) NOT NULL,
            version text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )
    """)
    op.execute("CREATE INDEX life_owner ON life_runs(owner_digest, created_at)")
    op.execute("""
        CREATE TABLE life_entries (
            run_id uuid REFERENCES life_runs(id),
            revision integer CHECK (revision >= 0),
            request_id uuid NOT NULL,
            action text NOT NULL,
            postings jsonb NOT NULL,
            PRIMARY KEY(run_id, revision),
            UNIQUE(run_id, request_id)
        )
    """)


def downgrade():
    op.drop_table("life_entries")
    op.drop_table("life_runs")
