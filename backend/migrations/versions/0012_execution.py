"""Enable new books without changing v1 journal amounts."""
from alembic import op

revision = "0012_execution"
down_revision = "0011_investments"


def upgrade():
    op.execute("""
        ALTER TABLE ledger_accounts DROP CONSTRAINT ledger_accounts_check,
        ADD CONSTRAINT ledger_registered_scale CHECK (places=CASE
            WHEN commodity='INR' THEN 2 WHEN commodity LIKE '%-INR' THEN 8
            WHEN commodity IN ('EDU-002','EDU-006') THEN 3 ELSE 0 END)
    """)
    op.execute("""
        ALTER TABLE investment_accounts DROP CONSTRAINT investment_accounts_rules_check,
        ADD CONSTRAINT investment_rule_set CHECK (rules='investment-fixture-v1' OR
            (rules='reference-v1' AND engine='life-session-v8'))
    """)
    op.execute("""
        CREATE FUNCTION registered_investment_unit() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
          IF NEW.commodity LIKE 'EDU-%' AND (NEW.commodity NOT IN
              ('EDU-001','EDU-002','EDU-003','EDU-006') OR NOT EXISTS
              (SELECT FROM ledger_books WHERE id=NEW.book_id AND version='ledger-life-v2'
               AND purpose='life' AND input_version='fictional-inr-v1')) THEN
            RAISE EXCEPTION 'Unsupported commodity' USING ERRCODE='23514';
          END IF;
          RETURN NEW;
        END $$
    """)
    op.execute("""
        CREATE TRIGGER investment_unit BEFORE INSERT ON ledger_accounts
        FOR EACH ROW EXECUTE FUNCTION registered_investment_unit()
    """)


def downgrade():
    raise RuntimeError("Retain execution history and restore a verified backup if required.")
