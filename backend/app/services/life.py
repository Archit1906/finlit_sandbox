from decimal import Decimal
from itertools import groupby
from fastapi import HTTPException
from app.services.access import owned_run

from app.engines import life
from app.repositories import life as repo
from app.services.insights import inspect_run


def execute(engine, credentials, run_id, command=None):
    with engine.begin() as db:
        owner = credentials.owner(db, "life")
        if run_id is None:
            if command and command.action == "library":
                result = []
                for run_key, rows in groupby(repo.library(db, owner, life.VERSION), lambda r: r["id"]):
                    entries = list(rows)
                    state = life.replay(entries)
                    result.append(dict(id=run_key, name=entries[0]["name"], branch=entries[0]["branch"],
                                       date=state["date"], revision=state["revision"], status=state["status"]))
                return result
            return [dict(row) for row in repo.runs(db, owner)]
        if command and command.action == "open":
            values = (Decimal("60000"), Decimal("120000"), Decimal("0")) if command.source == "example" else (
                Decimal(command.cash), Decimal("0"), Decimal(command.debt))
            initial = life.opening(*values)
            if repo.create(db, owner, run_id, command.name, life.VERSION):
                repo.append(db, run_id, 0, run_id, "open", initial)
        run = owned_run(db, owner, run_id)
        if run["version"] != life.VERSION:
            raise HTTPException(409, "Exercise version unavailable.")
        entries = repo.entries(db, run_id)
        if command and command.action in ("inspect", "fork"):
            return inspect_run(db, owner, run, entries, command)
        if command and command.action == "open":
            if command.name != run["name"] or initial != entries[0]["postings"]:
                raise HTTPException(409, "Run identifier already used.")
        elif command:
            prior = next((e for e in entries if e["request_id"] == command.key), None)
            if prior:
                if prior["action"] != command.action or prior["revision"] != command.revision + 1:
                    raise HTTPException(409, "Conflicting request.")
                entries = entries[:prior["revision"] + 1]
            else:
                state = life.replay(entries)
                if command.revision != state["revision"]:
                    raise HTTPException(409, "Run changed. Reload the latest state.")
                try:
                    postings = life.propose(state, command.action)
                except life.Blocked as exc:
                    raise HTTPException(409, str(exc)) from exc
                repo.append(db, run_id, len(entries), command.key, command.action, postings)
                entries = repo.entries(db, run_id)
        return {**run, **life.replay(entries)}
