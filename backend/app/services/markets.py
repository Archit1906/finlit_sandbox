from fastapi import HTTPException

from app.engines.markets import Book
from app.engines.quotes import VERSION
from app.repositories import markets
from app.schemas.markets import Command


def execute(engine, credentials, market, command):
    if market != "stocks":
        raise HTTPException(410, "Practice market retired.")
    with engine.begin() as db:
        owner = credentials.owner(db, "practice")
        record = markets.lock(db, owner, market, VERSION)
        if record["version"] != VERSION:
            raise HTTPException(409, "Unsupported exercise version.")
        rows = markets.history(db, record["id"])
        book = Book(market)
        revision = 0
        for row in rows:
            revision += 1
            prior = Command.model_validate(row["command"])
            book.apply(prior, revision)
            if row["revision"] != revision or book.postings != row["postings"]:
                raise HTTPException(409, "Journal reconciliation failed.")
            if command and command.key == row["command_id"]:
                if command != prior:
                    raise HTTPException(409, "Request identifier already used.")
                return book.snapshot(revision)
        if not command:
            return book.snapshot(revision)
        if command.revision != revision:
            raise HTTPException(409, "Practice account changed. Refresh before continuing.")
        try:
            result = book.apply(command, revision + 1)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        if command.action == "preview":
            return result
        markets.append(db, record["id"], revision + 1, command.key,
                       command.model_dump(mode="json"), book.postings)
        return book.snapshot(revision + 1)
