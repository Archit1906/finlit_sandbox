"""Immutable provenance for life exercise alternatives."""
from alembic import op

revision = "0003_branches"
down_revision = "0002_markets"


def upgrade():
    op.execute("""
        CREATE TABLE life_branches (
            child uuid PRIMARY KEY REFERENCES life_runs(id) ON DELETE CASCADE,
            parent uuid NOT NULL REFERENCES life_runs(id) ON DELETE CASCADE,
            source_revision integer NOT NULL,
            fork_revision integer NOT NULL,
            choice text NOT NULL,
            CHECK (child <> parent AND fork_revision < source_revision)
        )
    """)
    op.execute("CREATE INDEX branches_parent ON life_branches(parent)")


def downgrade():
    op.drop_table("life_branches")
