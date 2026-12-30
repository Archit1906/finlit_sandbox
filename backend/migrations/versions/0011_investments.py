"""Dormant investment account journal. No backfill or engine activation."""
from alembic import op

revision = "0011_investments"
down_revision = "0010_simulations"


def upgrade():
    op.execute("""
        CREATE UNIQUE INDEX investment_session_owner
        ON simulation_sessions(id,user_id,owner_digest,book_id)
    """)
    op.execute("""
        CREATE TABLE investment_accounts (
            id uuid PRIMARY KEY,
            simulation_id uuid NOT NULL UNIQUE,
            user_id uuid NOT NULL,
            owner_digest char(64) NOT NULL,
            book_id uuid NOT NULL UNIQUE,
            engine text NOT NULL CHECK (length(engine)>0),
            rules text NOT NULL CHECK (rules='investment-fixture-v1'),
            catalogue text NOT NULL CHECK (catalogue='catalogue-v1'),
            basis_policy text NOT NULL CHECK (basis_policy='fifo-v1'),
            UNIQUE(id,book_id),
            FOREIGN KEY(simulation_id,user_id,owner_digest,book_id)
                REFERENCES simulation_sessions(id,user_id,owner_digest,book_id)
        )
    """)
    op.execute("""
        CREATE FUNCTION investment_engine_check() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            IF NOT EXISTS (SELECT FROM simulation_sessions WHERE id=NEW.simulation_id
                           AND versions->>'engine'=NEW.engine) THEN
                RAISE EXCEPTION 'Wrong simulation engine' USING ERRCODE='23514';
            END IF;
            RETURN NEW;
        END $$
    """)
    op.execute("""
        CREATE TRIGGER validate_investment_engine BEFORE INSERT ON investment_accounts
        FOR EACH ROW EXECUTE FUNCTION investment_engine_check()
    """)
    op.execute("""
        CREATE TABLE investment_entries (
            account_id uuid NOT NULL,
            book_id uuid NOT NULL,
            cursor bigint NOT NULL,
            request_id uuid NOT NULL,
            effective date NOT NULL,
            kind text NOT NULL CHECK (kind IN ('fund','withdraw','hold_cash','release_cash',
                'acquire','hold_units','release_units','dispose','settle','fee','income')),
            instrument text CHECK (instrument IN ('edu-001','edu-002','edu-003','edu-004','edu-005','edu-006')),
            quantity numeric CHECK (quantity>0 AND quantity<1e18 AND scale(quantity)<=
                CASE WHEN instrument IN ('edu-002','edu-006') THEN 3 ELSE 0 END),
            amount numeric CHECK (amount>0 AND amount<1e18 AND scale(amount)<=2),
            related uuid,
            PRIMARY KEY(account_id,request_id),
            UNIQUE(book_id,cursor),
            FOREIGN KEY(account_id,book_id) REFERENCES investment_accounts(id,book_id),
            FOREIGN KEY(book_id,cursor) REFERENCES ledger_transactions(book_id,revision),
            FOREIGN KEY(account_id,related) REFERENCES investment_entries(account_id,request_id),
            CHECK (related<>request_id),
            CHECK ((kind IN ('acquire','hold_units','release_units','dispose'))=(instrument IS NOT NULL)),
            CHECK ((instrument IS NULL)=(quantity IS NULL)),
            CHECK ((kind NOT IN ('hold_units','release_units'))=(amount IS NOT NULL)),
            CHECK ((kind IN ('release_cash','acquire','release_units','dispose','settle'))=(related IS NOT NULL))
        )
    """)
    for table in ("investment_accounts", "investment_entries"):
        op.execute(f"""
            CREATE TRIGGER immutable_investment BEFORE UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION immutable_ledger_row()
        """)


def downgrade():
    raise RuntimeError("Preserve investment records pending a reviewed restore.")
