"""One authorized PostgreSQL transaction for metadata, receipts and ledger changes."""
from collections import deque
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException

from app.engines import wallets
from app.repositories import profiles as profile_repo, wallets as repo
from app.schemas.ledger import BookSpec, CashTransfer
from app.schemas.wallets import Create, Transfer
from app.services import profiles
from app.services.access import Credentials, authorized, require_owned
from app.services.ledger import Ledger, conflict, verify


def reference(service, user, book):
    locked = service.lock(book, "life")
    return require_owned(next(iter(repo.directory(service.db, user, locked["owner_digest"], book)), None))


def snapshot(service, book, *, on_entry=None, accounts=None):
    state = service.reconstruct(book, "life", on_entry=on_entry)
    verify(service.db, book, state)
    try:
        return wallets.integrated(state, repo.accounts(service.db, book) if accounts is None else accounts)
    except (ValueError, ArithmeticError) as exc:
        raise HTTPException(409, "Wallet reconciliation failed.") from exc


def read(request, response, book=None, kind=None, archived=None):
    with authorized(request) as (db, actor):
        user = actor["user_id"]
        service = Ledger(db, Credentials(request, response))
        if book is None:
            return repo.directory(db, user, service.owner("life"))
        ref = reference(service, user, book)
        view = snapshot(service, book)
        view["accounts"] = [a for a in view["accounts"] if (kind is None or a["kind"] == kind)
                            and (archived is None or a["archived"] == archived)]
        return dict(ref, **view)


def overview(request, response, profile, version):
    """Read the profile, verified wallet and recent postings at one locked revision."""
    with authorized(request) as (db, actor):
        user = actor["user_id"]
        profile_repo.serialize(db, user)
        profiles.check_version(profiles.owned(db, user, profile), version)
        service = Ledger(db, Credentials(request, response))
        owner = service.owner("life")
        book = repo.linked(db, profile)
        if not book or not repo.directory(db, user, owner, book):
            return dict(wallet=None, recent=[])
        ref = reference(service, user, book)
        entries = deque(maxlen=5)
        wallet = dict(ref, **snapshot(service, book, on_entry=entries.append))
        recent = [dict(revision=e["revision"], kind=e["kind"], recorded_at=e["recorded_at"],
                       tick=e["tick"], request_id=e["request_id"], postings=e["legs"])
                  for e in reversed(entries)]
        return dict(wallet=wallet, recent=recent)


def history(request, response, book, account, after, limit):
    with authorized(request) as (db, actor):
        service = Ledger(db, Credentials(request, response))
        reference(service, actor["user_id"], book)
        rows = repo.accounts(db, book)
        kind = require_owned(next((a for a in rows if a["id"] == account), None))["kind"]
        require_owned(kind != "integrated_crypto")
        result = []

        def collect(entry):
            if entry["revision"] <= after or len(result) >= limit:
                return
            legs = [leg for leg in entry["legs"] if wallets.belongs(kind, *leg[:2])]
            if legs:
                result.append(dict(revision=entry["revision"], kind=entry["kind"], recorded_at=entry["recorded_at"],
                                   tick=entry["tick"], request_id=entry["request_id"], postings=legs))

        # Finish replay and projection checks even after the requested page is full.
        snapshot(service, book, on_entry=collect, accounts=rows)
        return result


def initialize(service, user, command):
    db = service.db
    profile = profiles.owned(db, user, command.profile_id)
    profiles.check_version(profile, command.profile_version)
    if repo.linked(db, command.profile_id):
        conflict("Profile already has a wallet. Check the original life workspace.")
    book = service.create_book(BookSpec(id=uuid4(), purpose="life"))
    repo.pin(db, user, book, command)
    for kind in ("bank", "liability"):
        repo.create(db, book, kind)
    return book, service.open_profile(book, profile["setup"])


def change(service, book, command):
    db = service.db
    # Ledger.post already replays and checks projections before moving funds.
    rows = repo.accounts(db, book) if isinstance(command, Transfer) else snapshot(service, book)["accounts"]
    accounts = {row["id"]: row for row in rows}
    if isinstance(command, Create):
        if any(row["kind"] == command.kind for row in accounts.values()):
            conflict("Account exists. Restore it if archived.")
        repo.create(db, book, command.kind)
    elif isinstance(command, Transfer):
        source = require_owned(accounts.get(command.source))
        target = require_owned(accounts.get(command.destination))
        if (source == target or source["archived"] or target["archived"]
                or source["kind"] not in wallets.CASH or target["kind"] not in wallets.CASH):
            raise HTTPException(422, "Choose two different active cash accounts in this wallet.")
        last = service.journal(book, "life", command.revision - 1, 1) if command.revision else []
        return service.post(book, "life", CashTransfer(
            key=command.key, revision=command.revision, tick=last[0]["tick"] if last else 0,
            kind="cash_transfer", source=wallets.CASH[source["kind"]],
            destination=wallets.CASH[target["kind"]], amount=command.amount))
    else:
        row = require_owned(accounts.get(command.account_id))
        if row["archived"] != (command.action == "restore"):
            conflict("Account state changed.")
        if command.action == "select":
            repo.select(db, book, row["kind"])
        elif command.action == "archive":
            if (row["kind"] in ("bank", "liability") or Decimal(row["settled"]) or row["positions"]):
                conflict("Only empty optional accounts can be archived.")
            if row["selected"]:
                repo.select(db, book, "bank")
            repo.archive(db, book, row["id"], True)
        else:
            repo.archive(db, book, row["id"], False)
    return command.revision


def mutate(request, response, command, book=None):
    with authorized(request) as (db, actor):
        user = actor["user_id"]
        profile_repo.serialize(db, user)
        service = Ledger(db, Credentials(request, response))
        prior = repo.prior(db, user, command.key)
        if prior:
            reference(service, user, prior["book_id"])
            if (prior["command"] != command.model_dump(mode="json")
                    or (book is not None and prior["book_id"] != book)):
                conflict("Wallet request key already used.")
            return {k: prior[k] for k in ("book_id", "version", "revision")}
        if book is None:
            book, revision = initialize(service, user, command)
            version = 1
        else:
            ref = reference(service, user, book)
            if (command.version, command.revision) != (ref["version"], ref["revision"]):
                conflict("Wallet changed. Reload before continuing.")
            revision = change(service, book, command)
            version = command.version + 1
        snapshot(service, book)
        return repo.record(db, user, command, book, version, revision)
