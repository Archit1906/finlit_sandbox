"""Profile-backed account metadata. Monetary balances remain in the ledger."""
from alembic import op

revision = "0009_wallets"
down_revision = "0008_ledger"


def upgrade():
    op.execute("""
        CREATE TABLE wallets (
            book_id uuid PRIMARY KEY REFERENCES ledger_books,
            user_id uuid NOT NULL,
            profile_id uuid NOT NULL UNIQUE,
            profile_version integer NOT NULL,
            created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            UNIQUE(user_id,book_id),
            FOREIGN KEY(user_id,profile_id) REFERENCES financial_profiles(user_id,id),
            FOREIGN KEY(profile_id,profile_version) REFERENCES financial_profile_versions(profile_id,version)
        )
    """)
    op.execute("""
        CREATE TABLE wallet_accounts (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            book_id uuid NOT NULL REFERENCES wallets,
            kind text NOT NULL CHECK (kind IN ('bank','savings','emergency','investment_cash',
                                                'integrated_stocks','integrated_crypto','liability')),
            selected boolean NOT NULL DEFAULT false,
            archived boolean NOT NULL DEFAULT false,
            CHECK (NOT archived OR (NOT selected AND kind NOT IN ('bank','liability'))),
            UNIQUE(book_id,kind)
        )
    """)
    op.execute("CREATE UNIQUE INDEX selected_wallet_account ON wallet_accounts(book_id) WHERE selected")
    op.execute("""
        CREATE TABLE wallet_requests (
            user_id uuid NOT NULL,
            request_id uuid NOT NULL,
            book_id uuid NOT NULL,
            version bigint NOT NULL CHECK(version>0),
            revision bigint NOT NULL CHECK(revision>=0),
            command jsonb NOT NULL,
            recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
            PRIMARY KEY(user_id,request_id),
            UNIQUE(book_id,version),
            FOREIGN KEY(user_id,book_id) REFERENCES wallets(user_id,book_id)
        )
    """)
    for table in ("wallets", "wallet_requests"):
        op.execute(f"""
            CREATE TRIGGER wallet_immutable BEFORE UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION immutable_ledger_row()
        """)
    op.execute("""
        CREATE TRIGGER wallet_account_identity BEFORE UPDATE OF id,book_id,kind OR DELETE ON wallet_accounts
        FOR EACH ROW EXECUTE FUNCTION immutable_ledger_row()
    """)
    op.execute("""
        ALTER TABLE ledger_balances ADD CONSTRAINT wallet_cash_nonnegative
        CHECK (account NOT IN ('emergency','investment_cash') OR balance>=0)
    """)


def downgrade():
    raise RuntimeError("Preserve wallet history pending reviewed restore.")
