"""Allow opt-in automatic sessions without converting manual accounts."""
from alembic import op

revision = "0013_automatic"
down_revision = "0012_execution"


def upgrade():
    op.execute("""
        ALTER TABLE investment_accounts DROP CONSTRAINT investment_rule_set,
        ADD CONSTRAINT investment_rule_set CHECK (rules='investment-fixture-v1' OR
            (rules='reference-v1' AND engine IN ('life-session-v8','life-session-v9')))
    """)


def downgrade():
    raise RuntimeError("Keep verified v9 history. Restore a compatible backup for recovery.")
