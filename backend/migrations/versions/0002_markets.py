"""Separate guest practice streams for stocks and crypto."""
from alembic import op

revision = "0002_markets"
down_revision = "0001_life"


def upgrade():
    op.execute("""
        CREATE TABLE practice_books (
            id uuid PRIMARY KEY,
            owner_digest char(64) NOT NULL,
            market text NOT NULL CHECK (market IN ('stocks','crypto')),
            version text NOT NULL,
            UNIQUE(owner_digest, market)
        )
    """)
    op.execute("""
        CREATE TABLE practice_events (
            book_id uuid NOT NULL REFERENCES practice_books(id),
            revision bigint NOT NULL CHECK (revision > 0),
            command_id uuid NOT NULL,
            command jsonb NOT NULL,
            postings jsonb NOT NULL,
            PRIMARY KEY(book_id, revision),
            UNIQUE(book_id, command_id)
        )
    """)


def downgrade():
    op.drop_table("practice_events")
    op.drop_table("practice_books")
