"""Add an isolated, commodity-balanced journal without altering legacy streams."""
from alembic import op

revision = "0008_ledger"
down_revision = "0007_profiles"


def upgrade():
    op.execute("""
        CREATE TABLE ledger_books (
            id uuid PRIMARY KEY,
            owner_digest char(64) NOT NULL,
            purpose text NOT NULL CHECK (purpose IN ('life','branch','stocks','crypto')),
            currency text NOT NULL CHECK (currency='INR'),
            version text NOT NULL,
            input_version text NOT NULL,
            parent_id uuid,
            fork_revision bigint,
            revision bigint NOT NULL DEFAULT 0 CHECK (revision>=0),
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            UNIQUE(owner_digest,id),
            FOREIGN KEY(owner_digest,parent_id) REFERENCES ledger_books(owner_digest,id),
            CHECK (id<>parent_id),
            CHECK ((purpose='branch' AND parent_id IS NOT NULL AND fork_revision IS NOT NULL
                    AND fork_revision>0) OR
                   (purpose<>'branch' AND parent_id IS NULL AND fork_revision IS NULL))
        )
    """)
    op.execute("""
        CREATE TABLE ledger_accounts (
            book_id uuid NOT NULL REFERENCES ledger_books,
            account text NOT NULL CHECK (length(account) BETWEEN 1 AND 48),
            commodity text NOT NULL CHECK (commodity ~ '^[A-Z][A-Z0-9-]{0,31}$'),
            places smallint NOT NULL CHECK (places=CASE WHEN commodity='INR' THEN 2
                                             WHEN commodity LIKE '%-INR' THEN 8 ELSE 0 END),
            PRIMARY KEY(book_id,account,commodity),
            UNIQUE(book_id,account,commodity,places)
        )
    """)
    op.execute("""
        CREATE TABLE ledger_transactions (
            book_id uuid NOT NULL REFERENCES ledger_books,
            revision bigint NOT NULL CHECK (revision>0),
            kind text NOT NULL,
            tick bigint NOT NULL CHECK (tick>=0),
            price_inr numeric CHECK (price_inr>0 AND price_inr<1000000000000000000
                                     AND scale(price_inr)<=2),
            CHECK ((kind IN ('purchase','sale'))=(price_inr IS NOT NULL)),
            actor_id uuid REFERENCES app_users,
            command jsonb NOT NULL CHECK (jsonb_typeof(command)='object'),
            reversal_of bigint CHECK (reversal_of < revision),
            leg_count smallint NOT NULL CHECK (leg_count IN (2,4)),
            recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            PRIMARY KEY(book_id,revision),
            UNIQUE(book_id,reversal_of),
            CHECK ((kind='adjustment')=(reversal_of IS NOT NULL)),
            FOREIGN KEY(book_id,reversal_of) REFERENCES ledger_transactions
        )
    """)
    op.execute("""
        CREATE TABLE ledger_receipts (
            book_id uuid NOT NULL,
            request_id uuid NOT NULL,
            revision bigint NOT NULL,
            fingerprint char(64) NOT NULL,
            PRIMARY KEY(book_id,request_id),
            UNIQUE(book_id,revision),
            FOREIGN KEY(book_id,revision) REFERENCES ledger_transactions
        )
    """)
    op.execute("""
        CREATE TABLE ledger_postings (
            book_id uuid NOT NULL,
            revision bigint NOT NULL,
            account text NOT NULL,
            commodity text NOT NULL,
            places smallint NOT NULL,
            amount numeric NOT NULL CHECK (amount<>0 AND abs(amount)<1000000000000000000
                                            AND scale(amount)<=places),
            PRIMARY KEY(book_id,revision,commodity,account),
            FOREIGN KEY(book_id,revision) REFERENCES ledger_transactions,
            FOREIGN KEY(book_id,account,commodity,places) REFERENCES ledger_accounts
                (book_id,account,commodity,places)
        )
    """)
    op.execute("""
        CREATE TABLE ledger_balances (
            book_id uuid NOT NULL,
            account text NOT NULL,
            commodity text NOT NULL,
            places smallint NOT NULL,
            balance numeric NOT NULL CHECK (abs(balance)<1000000000000000000
                                            AND scale(balance)<=places),
            CHECK (account NOT IN ('available','held','savings') OR balance>=0),
            CHECK (account<>'principal' OR balance<=0),
            PRIMARY KEY(book_id,account,commodity),
            FOREIGN KEY(book_id,account,commodity,places) REFERENCES ledger_accounts
                (book_id,account,commodity,places)
        )
    """)
    op.execute("""
        CREATE TABLE ledger_reservations (
            book_id uuid NOT NULL,
            id uuid NOT NULL,
            commodity text NOT NULL,
            account text NOT NULL DEFAULT 'held' CHECK (account='held'),
            places smallint NOT NULL,
            remaining numeric NOT NULL CHECK (remaining>=0 AND remaining<1000000000000000000
                                              AND scale(remaining)<=places),
            PRIMARY KEY(book_id,id),
            FOREIGN KEY(book_id,id) REFERENCES ledger_receipts(book_id,request_id),
            FOREIGN KEY(book_id,account,commodity,places) REFERENCES ledger_accounts
                (book_id,account,commodity,places)
        )
    """)
    op.execute("""
        CREATE TABLE ledger_reconciliations (
            book_id uuid NOT NULL REFERENCES ledger_books,
            request_id uuid NOT NULL,
            revision bigint NOT NULL,
            matched boolean NOT NULL,
            actor_id uuid REFERENCES app_users,
            details jsonb NOT NULL,
            checked_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            PRIMARY KEY(book_id,request_id)
        )
    """)
    op.execute("""
        CREATE FUNCTION verify_ledger_entry() RETURNS trigger LANGUAGE plpgsql AS $$
        DECLARE expected integer;
        BEGIN
            SELECT leg_count INTO expected FROM ledger_transactions
              WHERE book_id=NEW.book_id AND revision=NEW.revision;
            IF (SELECT count(*) FROM ledger_postings
                WHERE book_id=NEW.book_id AND revision=NEW.revision) <> expected
               OR EXISTS (SELECT commodity FROM ledger_postings
                 WHERE book_id=NEW.book_id AND revision=NEW.revision
                 GROUP BY commodity HAVING sum(amount)<>0)
               OR NOT EXISTS (SELECT FROM ledger_receipts
                 WHERE book_id=NEW.book_id AND revision=NEW.revision)
            THEN RAISE EXCEPTION 'Incomplete or unbalanced ledger entry' USING ERRCODE='23514';
            END IF;
            RETURN NULL;
        END;
        $$
    """)
    for table in ("ledger_transactions", "ledger_postings"):
        op.execute(f"""
            CREATE CONSTRAINT TRIGGER balanced_entry AFTER INSERT ON {table}
            DEFERRABLE INITIALLY DEFERRED FOR EACH ROW EXECUTE FUNCTION verify_ledger_entry()
        """)
    op.execute("""
        CREATE FUNCTION immutable_ledger_row() RETURNS trigger LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION 'Append a correction instead of editing the ledger' USING ERRCODE='23514';
        END;
        $$
    """)
    for table in ("ledger_accounts", "ledger_transactions", "ledger_postings",
                  "ledger_receipts", "ledger_reconciliations"):
        op.execute(f"""
            CREATE TRIGGER ledger_immutable BEFORE UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION immutable_ledger_row()
        """)
    op.execute("""
        CREATE TRIGGER immutable_book_context BEFORE UPDATE OF
            id,owner_digest,purpose,currency,version,input_version,parent_id,fork_revision,created_at
            ON ledger_books FOR EACH ROW EXECUTE FUNCTION immutable_ledger_row()
    """)


def downgrade():
    raise RuntimeError("Retain journal history until a reviewed restore plan exists.")
