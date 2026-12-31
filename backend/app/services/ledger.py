"""Server-side accounting API. No browser can submit arbitrary posting pairs."""
from contextlib import contextmanager
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException

from app.engines import ledger, quotes
from app.repositories import ledger as repo
from app.schemas.ledger import Adjustment, BookSpec, Cash, CashTransfer, Instruction, Release, Reserve, Trade, parse
from app.services.access import digest, require_owned


def conflict(message):
    raise HTTPException(409, message)


def fingerprint(command):
    return digest(command.model_dump_json())


def replay(db, book, through=None, observe=None, on_entry=None):
    end = book["revision"] if through is None else through
    if not 0 <= end <= book["revision"]:
        conflict("Unavailable journal revision.")
    from app.engines.execution import Book
    from app.schemas.execution import Posting
    integrated = book["version"]=="ledger-life-v2"
    state = (Book if integrated else ledger.State)(book["purpose"])
    if observe:
        observe(state)
    for row in repo.history(db, book["id"], through=end):
        try:
            cmd = (Posting.model_validate(row["command"]) if integrated and row["kind"]=="investment"
                   else parse.validate_python(row["command"]))
            entry = state.post(cmd)
            recorded = {(u, a): Decimal(v) for u, a, v in row["legs"]}
        except (ValueError, ArithmeticError):
            conflict("Journal cannot be reproduced.")
        if (row["revision"] != len(state.entries) or row["kind"] != cmd.kind or
                row["tick"] != cmd.tick or row["request_id"] != cmd.key or
                row["reversal_of"] != getattr(cmd, "target", None) or
                row["price_inr"] != (Decimal(cmd.price) if isinstance(cmd, Trade) else None) or
                row["fingerprint"] != fingerprint(cmd) or recorded != entry.legs):
            conflict("Journal verification failed.")
        if on_entry:
            on_entry(row)
        if observe:
            observe(state)
    if len(state.entries) != end:
        conflict("Incomplete journal.")
    return state


def compare(db, book_id, state):
    balances, holds = repo.projections(db, book_id)
    return dict(balances=balances == state.balances, holds=holds == state.holds)


def verify(db, book_id, state):
    if not all(compare(db, book_id, state).values()):
        conflict("Projection drift. Reconcile before posting.")


class Ledger:
    """Use inside one engine.begin() block. Let failures escape to roll back."""

    def __init__(self, db, credentials):
        if not db.in_transaction():
            raise RuntimeError("Ledger requires a transaction")
        self.db = db
        self.credentials = credentials

    def owner(self, purpose):
        if purpose not in ("life", "branch", "stocks", "crypto"):
            raise ValueError("Unknown book purpose")
        domain = "life" if purpose in ("life", "branch") else "practice"
        return self.credentials.owner(self.db, domain)

    def actor(self):
        return self.credentials.actor["user_id"] if self.credentials.actor else None

    def lock(self, book_id, purpose):
        book = require_owned(repo.lock(self.db, self.owner(purpose), book_id))
        require_owned(book["purpose"] == purpose)
        if purpose=="life" and book["version"]=="ledger-life-v2" and book["input_version"]=="fictional-inr-v1":
            return book
        if book["version"] != ledger.VERSION or book["input_version"] != quotes.VERSION:
            conflict("Unsupported ledger or input version.")
        return book

    def create_book(self, spec: BookSpec, investment=False):
        owner = self.owner(spec.purpose)
        parent = None
        if spec.parent_id:
            parent = require_owned(repo.lock(self.db, owner, spec.parent_id))
            require_owned(parent["purpose"] in ("life", "branch"))
            if parent["version"] != ledger.VERSION or parent["input_version"] != quotes.VERSION:
                conflict("Unsupported parent version.")
            if spec.fork_revision > parent["revision"]:
                conflict("Parent revision unavailable.")
        created = repo.create(self.db, owner, spec, investment)
        book = self.lock(spec.id, spec.purpose)
        if (book["parent_id"], book["fork_revision"]) != (spec.parent_id, spec.fork_revision):
            conflict("Book identifier already used.")
        if created and parent:
            original = replay(self.db, parent, spec.fork_revision)
            branch = ledger.State("branch")
            for item in original.entries:
                entry = branch.post(item.command)
                repo.append(self.db, spec.id, self.actor(), branch, entry, fingerprint(item.command))
            verify(self.db, spec.id, original)
        return spec.id

    def post(self, book_id, purpose, command: Instruction):
        book = self.lock(book_id, purpose)
        cmd = parse.validate_python(command.model_dump())
        if isinstance(cmd, Adjustment):
            if not self.credentials.actor or self.credentials.actor["role"] != "admin":
                raise HTTPException(403, "Correction requires privileged authorization.")
        signature = fingerprint(cmd)
        receipt = repo.receipt(self.db, book_id, cmd.key)
        if receipt:
            if receipt["fingerprint"] != signature:
                conflict("Conflicting command key.")
            return receipt["revision"]
        if repo.report(self.db, book_id, cmd.key):
            conflict("Key used by reconciliation.")
        if book["revision"] != cmd.revision:
            conflict("Stale book revision.")
        state = replay(self.db, book)
        verify(self.db, book_id, state)
        try:
            entry = state.post(cmd)
        except (ValueError, ArithmeticError) as exc:
            raise HTTPException(422, "Invalid posting or insufficient funds.") from exc
        repo.append(self.db, book_id, self.actor(), state, entry, signature)
        verify(self.db, book_id, state)
        return len(state.entries)

    def append_month(self, book_id, purpose, state, commands):
        """Append a server-generated batch to this transaction's verified timeline."""
        book = self.lock(book_id, purpose)
        if purpose not in ("life", "branch") or book["revision"] != len(state.entries):
            conflict("Stale or incompatible monthly book.")
        for command in commands:
            if isinstance(command, CashTransfer):
                if {command.source, command.destination} not in (
                        {"available", "savings"}, {"available", "emergency"}):
                    raise ValueError("Unsupported savings transfer")
            elif not isinstance(command, Cash) or command.kind not in (
                    "income", "essential_expense", "discretionary_expense", "card_purchase",
                    "refund", "borrowing", "principal_repayment", "interest_accrual", "interest_payment"):
                raise ValueError("Unsupported monthly entry")
            entry = state.post(command)
            repo.append(self.db, book_id, self.actor(), state, entry, fingerprint(command))
        verify(self.db, book_id, state)

    def open_profile(self, book_id, setup):
        revision = 0
        for field, kind in (("savings", "opening"), ("debt", "opening_debt")):
            amount = setup[field]
            if Decimal(amount):
                revision = self.post(book_id, "life", Cash(kind=kind, key=uuid4(), tick=0,
                                                           revision=revision, amount=amount))
        return revision

    def reserve(self, book_id, purpose, **values):
        return self.post(book_id, purpose, Reserve(kind="reserve", **values))

    def release(self, book_id, purpose, **values):
        return self.post(book_id, purpose, Release(kind="release", **values))

    def reverse(self, book_id, purpose, **values):
        return self.post(book_id, purpose, Adjustment(kind="adjustment", **values))

    def reconstruct(self, book_id, purpose, through=None, *, on_entry=None):
        return replay(self.db, self.lock(book_id, purpose), through, on_entry=on_entry)

    def balances(self, book_id, purpose):
        state = self.reconstruct(book_id, purpose)
        verify(self.db, book_id, state)
        return state.balances

    def journal(self, book_id, purpose, after=0, limit=100):
        book = self.lock(book_id, purpose)
        if after < 0 or not 1 <= limit <= 500:
            raise ValueError("Invalid journal window")
        return repo.history(self.db, book_id, after, min(book["revision"], after + limit))

    def reconcile(self, book_id, purpose, key):
        book = self.lock(book_id, purpose)
        if repo.receipt(self.db, book_id, key):
            conflict("Key used by posting.")
        prior = repo.report(self.db, book_id, key)
        if prior:
            return dict(prior)
        state = replay(self.db, book)
        result = compare(self.db, book_id, state)
        return dict(repo.reconciliation(self.db, book_id, key, self.actor(), book["revision"], result))


@contextmanager
def transaction(engine, credentials):
    with engine.begin() as db:
        yield Ledger(db, credentials)
