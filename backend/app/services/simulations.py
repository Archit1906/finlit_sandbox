"""Account persistence. All mutations share the caller's PostgreSQL transaction."""
from secrets import token_hex
from uuid import uuid4

from fastapi import HTTPException

from app.engines import clock, debt, events, savings, simulations as engine
from app.repositories import profiles as profile_repo, simulations as repo
from app.schemas.ledger import BookSpec
from app.schemas.simulations import Advance, Financial, Complete, Create, Fork, Move, Require, Resolve, parse
from app.services import profiles
from app.services.access import Credentials, authorized, require_owned
from app.services.ledger import Ledger, conflict, replay, verify, fingerprint
from app.engines import execution, installments
from app.repositories import investments as journal_store, ledger as ledger_store
from app.schemas.execution import Confirm, SipConfirm


def summary(header, revision, state, current_date, updated_at):
    setup = header["setup"]
    fields = ("id", "profile_id", "profile_version", "book_id", "simulation_type", "start_date",
              "created_at", "parent_id", "fork_checkpoint", "original_decision", "original_choice", "alternative")
    return dict({k: header[k] for k in fields}, revision=revision, state=state, current_date=current_date,
                updated_at=updated_at, name=setup["name"], duration_days=setup["duration_days"],
                difficulty=setup.get("difficulty"))


def library(request, response, before, limit):
    with authorized(request) as (db, actor):
        user = actor["user_id"]
        owner = Credentials(request, response).owner(db, "life")
        if before:
            require_owned(repo.owned(db, user, owner, before))
        rows = repo.library(db, user, owner, before, limit+1)
        return dict(items=[summary(r, r["revision"], r["state"], r["current_date"], r["updated_at"])
                           for r in rows[:limit]], next_before=rows[limit-1]["id"] if len(rows)>limit else None)


class Timeline:
    def __init__(self, db, actor, credentials):
        self.db = db
        self.user = actor["user_id"]
        self.ledger = Ledger(db, credentials)
        self.owner = self.ledger.owner("life")

    def header(self, simulation):
        row = require_owned(repo.owned(self.db, self.user, self.owner, simulation))
        if row["versions"] not in (engine.LEGACY, engine.CALENDAR, engine.CASHFLOW, engine.BUDGET, engine.SAVINGS, engine.VERSIONS, engine.EVENTS, engine.INVEST, engine.INVEST_EVENTS, engine.AUTO, engine.AUTO_EVENTS):
            conflict("This simulation requires another engine or input version.")
        return row

    def evidence(self, header, cursors=None, through=None):
        book = self.ledger.lock(header["book_id"], header["purpose"])
        if cursors is None:
            cursors = {book["revision"]}
        evidence = {}
        journal = engine.fingerprint([])

        def record(state):
            nonlocal journal
            if state.entries:
                command = state.entries[-1].command.model_dump(mode="json")
                journal = engine.fingerprint([journal, command])
            if len(state.entries) in cursors:
                evidence[len(state.entries)] = engine.financial(state), journal

        state = replay(self.db, book, through, observe=record)
        if through is None or through == book["revision"]:
            verify(self.db, header["book_id"], state)
        if max(cursors) != len(state.entries):
            conflict("Uncheckpointed ledger change.")
        return evidence, state

    def verified(self, header, through=None, *, history=None, batch=None, movements=None, verified_rows=None, capture=None):
        rows = repo.history(self.db, header["id"], through)
        if not rows or (through is not None and rows[-1]["revision"] != through):
            conflict("Checkpoint unavailable.")
        context = execution.Context(header) if "investment" in header["versions"] else None
        previous, digest, origin = None, None, None
        if header["parent_id"]:
            # The parent checkpoint is immutable. Bind this fork to its exact prior digest.
            source = repo.history(self.db, header["parent_id"], header["fork_checkpoint"])[-1]
            origin, digest = source["snapshot"], source["digest"]
        try:
            cursors = [row["snapshot"]["ledger_cursor"] for row in rows]
            if any(type(c) is not int or c < 0 for c in cursors) or cursors != sorted(cursors):
                conflict("Invalid ledger cursor sequence.")
            evidence, state = self.evidence(header, set(cursors), cursors[-1] if through is not None else None)
            for index, row in enumerate(rows):
                cmd = parse.validate_python(row["command"])
                cursor = row["snapshot"]["ledger_cursor"]
                money, journal = evidence[cursor]
                if isinstance(cmd, (Confirm,SipConfirm)):
                    if not context:
                        conflict("Investment engine unavailable.")
                    postings = context.confirmed(previous,cmd)
                    if [e.command for e in state.entries[cmd.ledger_cursor:cursor]] != postings:
                        conflict("Investment journal mismatch.")
                    snapshot = execution.close(previous,money)
                elif isinstance(cmd, Financial):
                    plan = debt.manual(header, previous, cmd)
                    if [e.command for e in state.entries[cmd.ledger_cursor:cursor]] != plan[0]:
                        conflict("Debt history differs from journal.")
                    snapshot = debt.close(previous, money, plan)
                elif isinstance(cmd, Move):
                    plan = savings.manual(header, previous, cmd)
                    if state.entries[cmd.ledger_cursor].command != plan[0]:
                        conflict("Transfer differs from journal.")
                    snapshot = savings.close_manual(previous, money, plan)
                elif isinstance(cmd, (Advance, Resolve)):
                    plan = (events.resume(header,previous,cmd) if isinstance(cmd,Resolve)
                            else engine.calculate(header, previous, cmd.revision, cmd.ledger_cursor))
                    installments.finish(context, previous, plan)
                    actual = state.entries[cmd.ledger_cursor:cursor]
                    if [entry.command for entry in actual] != plan[0].entries:
                        conflict("Payment history differs from frozen assumptions.")
                    snapshot = engine.close_month(previous, cmd, money, plan)
                    if history is not None and not snapshot.get("pending"):
                        history.append(statement(header, row))
                else:
                    snapshot = engine.project(header, cmd, money, previous, origin)
                if context:
                    context.check(money)
                    if capture and context.active:
                        capture(context,snapshot)
                if movements is not None:
                    movements.extend(snapshot.get("movements", []))
                digest = engine.digest(header, digest, cmd, snapshot, journal)
                if (index != row["revision"] or row["request_id"] != cmd.key or
                        engine.fingerprint(snapshot) != engine.fingerprint(row["snapshot"]) or digest != row["digest"]):
                    conflict("Checkpoint does not match the journal and events.")
                previous = snapshot
            if context:
                journal_store.verify(self.db,header,context,cursors[-1],through is not None)
                state.investment = context
        except (ValueError, TypeError, LookupError, ArithmeticError) as exc:
            raise HTTPException(409, "Cannot reproduce checkpoint.") from exc
        if verified_rows is not None:
            verified_rows.extend(rows)
        if batch is not None:
            batch.update(state=state, journal=journal)
        return rows[-1]

    def save(self, header, command, previous=None, origin=None):
        (money, journal), = self.evidence(header)[0].values()
        try:
            snapshot = engine.project(header, command, money, previous and previous["snapshot"],
                                      origin and origin["snapshot"])
        except ValueError as exc:
            if command.action in ("goal", "reserve_plan"):
                raise HTTPException(422, "Check target, goal status and funded balance. Only empty goals can be archived.") from exc
            if command.action == "budget":
                raise HTTPException(422, "Check the category, unique mapping and editable session state.") from exc
            if command.action == "configure":
                raise HTTPException(422, "Check active periods, confirmation and included totals against the profile.") from exc
            raise HTTPException(409, "Invalid transition or decision. Reload the session.") from exc
        base = previous or origin
        digest = engine.digest(header, base and base["digest"], command, snapshot, journal)
        return repo.append(self.db, header, command, snapshot, digest)

    def create(self, command):
        profile = profiles.owned(self.db, self.user, command.profile_id)
        profiles.check_version(profile, command.profile_version)
        try:
            clock.calendar_at(command.start_date, profile["setup"]["duration_days"])
        except ValueError as exc:
            raise HTTPException(422, "Start date exceeds calendar range.") from exc
        investment = command.action.startswith("create_invest")
        book = self.ledger.create_book(BookSpec(id=uuid4(), purpose="life"), investment)
        self.ledger.open_profile(book, profile["setup"])
        simulation = uuid4()
        repo.create(self.db, dict(id=simulation, user_id=self.user, owner_digest=self.owner,
                    book_id=book, profile_id=command.profile_id, profile_version=command.profile_version,
                    start_date=command.start_date, versions={"create_invest_auto":engine.AUTO,
                    "create_invest_auto_events":engine.AUTO_EVENTS,"create_invest":engine.INVEST,
                    "create_invest_events":engine.INVEST_EVENTS,"create_events":engine.EVENTS}.get(command.action,engine.VERSIONS), seed=token_hex(16),
                    parent_id=None, fork_checkpoint=None, original_decision=None, original_choice=None,
                    alternative=None))
        return self.save(self.header(simulation), command)

    def fork(self, parent, command):
        if "investment" in parent["versions"]:
            conflict("Investment forks unavailable.")
        if command.checkpoint >= command.revision:
            conflict("Select the checkpoint before a recorded choice.")
        origin = self.verified(parent, command.checkpoint)
        row = repo.history(self.db, parent["id"], command.checkpoint+1)[-1]
        original = row["command"]
        if (original["action"] != "choose" or original["decision_id"] != str(command.decision_id)
                or original["choice"] == command.alternative):
            conflict("Choose a different option for the original decision.")
        cursor = origin["snapshot"]["ledger_cursor"]
        # Empty books have no ledger prefix. Lineage still points at the simulation checkpoint.
        spec = (BookSpec(id=uuid4(), purpose="branch", parent_id=parent["book_id"], fork_revision=cursor)
                if cursor else BookSpec(id=uuid4(), purpose="life"))
        book = self.ledger.create_book(spec)
        simulation = uuid4()
        repo.create(self.db, dict(parent, id=simulation, book_id=book, parent_id=parent["id"],
                    fork_checkpoint=command.checkpoint, original_decision=command.decision_id,
                    original_choice=original["choice"], alternative=command.alternative))
        return self.save(self.header(simulation), command, origin=origin)

    def invest(self,header,previous,command,state,journal):
        context = getattr(state,"investment",None)
        if not context:
            conflict("Create an investment-enabled session.")
        try:
            postings = context.confirmed(previous["snapshot"],command)
            if command.operation=="activate":
                journal_store.activate(self.db,header,context.state.account)
            for posting in postings:
                entry = state.post(posting)
                ledger_store.append(self.db,header["book_id"],self.user,state,entry,fingerprint(posting))
                journal_store.append(self.db,context.state.receipts[posting.key])
                journal = engine.fingerprint([journal,posting.model_dump(mode="json")])
            verify(self.db,header["book_id"],state)
            money = engine.financial(state)
            context.check(money)
            journal_store.verify(self.db,header,context,len(state.entries),False)
            snapshot = execution.close(previous["snapshot"],money)
        except (ValueError,ArithmeticError) as exc:
            raise HTTPException(409,"Investment could not be confirmed. Refresh and review again.") from exc
        digest = engine.digest(header,previous["digest"],command,snapshot,journal)
        return repo.append(self.db,header,command,snapshot,digest)

    def finance(self, header, previous, command, state, journal):
        try:
            plan = debt.manual(header, previous["snapshot"], command)
            self.ledger.append_month(header["book_id"], header["purpose"], state, plan[0])
            for entry in plan[0]:
                journal = engine.fingerprint([journal,entry.model_dump(mode="json")])
            snapshot = debt.close(previous["snapshot"], engine.financial(state), plan)
        except (ValueError, ArithmeticError) as exc:
            raise HTTPException(409, "Check debt terms, available credit, cash, dues and session state.") from exc
        digest = engine.digest(header, previous["digest"], command, snapshot, journal)
        return repo.append(self.db, header, command, snapshot, digest)

    def move(self, header, previous, command, state, journal):
        try:
            plan = savings.manual(header, previous["snapshot"], command)
            self.ledger.append_month(header["book_id"], header["purpose"], state, [plan[0]])
            journal = engine.fingerprint([journal, plan[0].model_dump(mode="json")])
            snapshot = savings.close_manual(previous["snapshot"], engine.financial(state), plan)
        except (ValueError, ArithmeticError) as exc:
            raise HTTPException(409, "Check available funds, target, unpaid essentials and session state.") from exc
        digest = engine.digest(header, previous["digest"], command, snapshot, journal)
        return repo.append(self.db, header, command, snapshot, digest)

    def advance(self, header, previous, command, state, journal):
        try:
            plan = (events.resume(header,previous["snapshot"],command) if isinstance(command,Resolve)
                    else engine.calculate(header, previous["snapshot"], command.revision, command.ledger_cursor))
            entries = plan[0].entries
            household = len(entries)
            context = getattr(state, "investment", None)
            installments.finish(context, previous["snapshot"], plan)
            self.ledger.append_month(header["book_id"], header["purpose"], state, entries[:household])
            for posting in entries[household:]:
                entry = state.post(posting)
                ledger_store.append(self.db, header["book_id"], self.user, state, entry, fingerprint(posting))
                journal_store.append(self.db, context.state.receipts[posting.key])
            if context and "automatic" in header["versions"]:
                if len(entries) > household:
                    verify(self.db, header["book_id"], state)
                    journal_store.verify_appended(self.db, header, context, entries[household:])
                context.check(engine.financial(state))
            for entry in plan[0].entries:
                journal = engine.fingerprint([journal, entry.model_dump(mode="json")])
            snapshot = engine.close_month(previous["snapshot"], command, engine.financial(state), plan)
        except (ValueError, ArithmeticError) as exc:
            raise HTTPException(409, "Check the session state, ledger revision and financial limits.") from exc
        digest = engine.digest(header, previous["digest"], command, snapshot, journal)
        repo.append(self.db, header, command, snapshot, digest)
        return statement(header, dict(snapshot=snapshot, revision=snapshot["revision"], digest=digest))

    def execute(self, simulation, command, effects=None):
        profile_repo.serialize(self.db, self.user)
        prior = repo.prior(self.db, self.user, command.key)
        if prior:
            require_owned(prior["owner_digest"] == self.owner)
            target = {"create": None, "create_events": None, "create_invest":None, "create_invest_events":None, "create_invest_auto":None, "create_invest_auto_events":None, "fork": prior["parent_id"]}.get(prior["command"]["action"], prior["id"])
            if target != simulation or prior["command"] != command.model_dump(mode="json"):
                conflict("Simulation command key already used.")
            if isinstance(command, (Advance, Resolve)):
                header = self.header(simulation)
                return statement(header, self.verified(header, prior["revision"]))
            return dict(id=prior["id"], revision=prior["revision"])
        if isinstance(command, Create):
            return self.create(command)
        header = self.header(simulation)
        batch = {}
        previous = self.verified(header, batch=batch)
        if previous["revision"] != command.revision:
            conflict("Session changed. Reload the latest checkpoint before retrying.")
        if previous["snapshot"].get("pending") and not isinstance(command, Resolve):
            conflict("Resolve the pending life event first.")
        if isinstance(command, (Confirm,SipConfirm)):
            return self.invest(header,previous,command,**batch)
        if isinstance(command, Financial):
            return self.finance(header, previous, command, **batch)
        if isinstance(command, Move):
            return self.move(header, previous, command, **batch)
        if isinstance(command, (Advance, Resolve)):
            return self.advance(header, previous, command, **batch)
        if isinstance(command, Fork):
            return self.fork(header, command)
        if effects:
            if not isinstance(command, (Require, Complete)):
                raise ValueError("Only engine events can apply financial effects")
            effects(self.ledger, header["book_id"], header["purpose"])
        return self.save(header, command, previous=previous)


def statement(header, row):
    if row["snapshot"].get("pending"):
        return dict(id=header["id"],revision=row["revision"],digest=row["digest"],
                    ledger_cursor=row["snapshot"]["ledger_cursor"],pending=row["snapshot"]["pending"])
    return dict(id=header["id"], revision=row["revision"], digest=row["digest"],
                ledger_cursor=row["snapshot"]["ledger_cursor"], month=row["snapshot"]["month"])


def preview(request, response, simulation, revision):
    with authorized(request) as (db, actor):
        timeline = Timeline(db, actor, Credentials(request, response))
        header = timeline.header(simulation)
        snapshot = timeline.verified(header)["snapshot"]
        try:
            return engine.calculate(header, snapshot, revision, snapshot["ledger_cursor"])[1]
        except (ValueError, ArithmeticError) as exc:
            raise HTTPException(409, "Preview requires a current, running monthly session.") from exc


def months(request, response, simulation, before, limit, *, transfers=False, revision=None):
    with authorized(request) as (db, actor):
        timeline = Timeline(db, actor, Credentials(request, response))
        header = timeline.header(simulation)
        rows, through = [], None
        while len(rows) < (limit + before if transfers else limit):
            local = []
            if transfers:
                current = timeline.verified(header, through, movements=local)
                rows.extend(reversed(local))
            else:
                current = timeline.verified(header, through, history=local)
                rows.extend(r for r in reversed(local) if r["month"]["period"] < before)
            if through is None and revision is not None and current["revision"] != revision:
                conflict("History changed. Reopen the session.")
            if not header["parent_id"]:
                break
            through = header["fork_checkpoint"]
            header = timeline.header(header["parent_id"])
        return rows[before:before+limit] if transfers else rows[:limit]


def read(request, response, simulation, through=None):
    with authorized(request) as (db, actor):
        timeline = Timeline(db, actor, Credentials(request, response))
        header = timeline.header(simulation)
        row = timeline.verified(header, through)
        data = row["snapshot"]
        return dict(summary(header, row["revision"], data["state"], data["current_date"], row["recorded_at"]),
                    checkpoint=data, digest=row["digest"])


def mutate(request, response, command, simulation=None):
    with authorized(request) as (db, actor):
        return Timeline(db, actor, Credentials(request, response)).execute(simulation, command)


def analysis(request, response, simulation, revision, project, **filters):
    with authorized(request) as (db, actor):
        timeline = Timeline(db, actor, Credentials(request, response))
        header = timeline.header(simulation)
        rows, batch = [], {}
        latest = timeline.verified(header, verified_rows=rows, batch=batch)
        if revision is not None and revision != latest["revision"]:
            conflict("Session changed. Reopen the saved simulation.")
        try:
            return project(header, rows, batch["state"].entries, **filters)
        except (ValueError, ArithmeticError, LookupError) as exc:
            raise HTTPException(409, "Analysis could not be verified.") from exc


def overview(request, response, simulation):
    from app.engines import overview as report

    def project(header, rows, journal):
        row = rows[-1]
        s = row["snapshot"]
        metrics = report.project(header, rows, journal)
        return dict(summary(header,row["revision"],s["state"],s["current_date"],row["recorded_at"]),
                    checkpoint=s,
                    digest=row["digest"], overview=metrics)

    return analysis(request, response, simulation, None, project)
