"""Read a verified private timeline. There is no investment mutation route."""
from decimal import Decimal

from app.engines import sip, valuation
from app.engines.investments import draft, replay
from app.repositories import investments as store
from app.schemas.investments import Portfolio
from app.services.access import Credentials, authorized
from app.services.ledger import conflict
from app.services.simulations import Timeline


def portfolio(request, response, simulation, revision, before, limit):
    with authorized(request) as (db, actor):
        timeline = Timeline(db, actor, Credentials(request,response))
        header = timeline.header(simulation)
        batch = {}
        latest = timeline.verified(header, batch=batch)
        if latest["revision"] != revision:
            conflict("Session changed. Reopen the saved simulation.")
        ledger = batch["state"]
        book = header["book_id"]
        common = dict(simulation=simulation, book=book, engine=header["versions"]["engine"],
                      revision=revision, cursor=latest["snapshot"]["ledger_cursor"])
        if hasattr(ledger,"investment"):
            return integrated(ledger.investment,common,before,limit,latest["snapshot"])
        account = store.owned(db, header) if request.app.state.settings.environment=="test" else None
        if account is None:
            return Portfolio(**common, account=None, status="unsupported", investment_cash=None,
                             reserved_cash=None, pending=None, positions=[], transactions=[], more=False)
        try:
            entries = list(store.history(db, account, book))
            for e in entries:
                if e.cursor > common["cursor"] or ledger.entries[e.cursor-1].legs != draft(e):
                    conflict("Portfolio differs from journal.")
            opening = sum((e.legs.get(("INR","available"),Decimal(0))
                           for e in ledger.entries if e.command.kind=="opening"),Decimal(0))
            state = replay(account, book, entries, opening)
            for name in ("investment_cash","investment_reserved","settlement_claim"):
                if state.amount("INR",name) != ledger.balances.get(("INR",name),Decimal(0)):
                    conflict("Portfolio cash differs from journal.")
        except (ArithmeticError,ValueError,IndexError):
            conflict("Unable to reconcile portfolio.")
        page = [e for e in reversed(entries) if before is None or e.cursor < before]
        return Portfolio(**common, account=account, status="fixture",
                         investment_cash=f"{state.amount('INR','investment_cash'):.2f}",
                         reserved_cash=f"{state.amount('INR','investment_reserved'):.2f}",
                         pending=f"{state.amount('INR','settlement_claim'):.2f}",
                         positions=state.positions(), transactions=page[:limit], more=len(page)>limit)


def preview(request,response,simulation,order):
    from fastapi import HTTPException
    with authorized(request) as (db,actor):
        timeline = Timeline(db,actor,Credentials(request,response))
        header = timeline.header(simulation)
        batch = {}
        s = timeline.verified(header,batch=batch)["snapshot"]
        context = getattr(batch["state"],"investment",None)
        if not context:
            conflict("Create an investment-enabled session.")
        try:
            return context.order(s,order)[0]
        except (ValueError,ArithmeticError) as exc:
            raise HTTPException(409,str(exc) if type(exc) is ValueError else "Check amount and precision.") from exc


def schedules(context, snapshot):
    plans = {k: sip.summary(p, snapshot) for k,p in context.mandates.items()}
    for p in plans.values():
        p.update(executed=0, failed=0, skipped=0, contributed="0.00", covered=None)
    for receipt in context.history:
        if "plan" not in receipt:
            continue
        p = plans[receipt["plan"]["id"]]
        p["skipped"] += len(receipt.get("skipped", []))
        if "outcome" in receipt:
            p[receipt["outcome"]] += 1
            p["contributed"] = valuation.amount(Decimal(p["contributed"])+Decimal(receipt.get("amount","0")))
    available = context.state.amount("INR","investment_cash")
    for p in sorted((p for p in plans.values() if p["status"] in ("due","upcoming")),
                    key=lambda p:(p["next_due"], p["id"])):
        p["covered"] = available >= Decimal(p["amount"])
        if p["covered"]:
            available -= Decimal(p["amount"])
    return list(plans.values())


def integrated(context, common, before, limit, snapshot):
    state = context.state
    page = [row for row in reversed(context.history) if before is None or row["revision"]<before]
    # Keep siblings from a single close together under the exclusive revision cursor.
    if len(page)>limit:
        while limit<len(page) and page[limit]["revision"]==page[limit-1]["revision"]:
            limit+=1
    return Portfolio(**common, account=state.account if context.active else None,
                     status="active" if context.active else "uninitialized",
                     execution=snapshot["state"] in ("running","paused"),
                     investment_cash=f"{state.amount('INR','investment_cash'):.2f}" if context.active else None,
                     reserved_cash=valuation.amount(state.amount("INR","investment_reserved")) if context.active else None,
                     pending=valuation.amount(state.amount("INR","settlement_claim")) if context.active else None,
                     valuation=valuation.project(context,snapshot) if context.active else None,
                     session_date=snapshot["current_date"],running=snapshot["state"]=="running",
                     mandates=schedules(context,snapshot),
                     positions=state.positions(),transactions=[],receipts=page[:limit],more=len(page)>limit)


def performance(request,response,simulation,revision,before,limit):
    from app.schemas.investments import Performance
    with authorized(request) as (db,actor):
        timeline = Timeline(db,actor,Credentials(request,response))
        header = timeline.header(simulation)
        end = min(before if before is not None else revision+1,revision+1)
        items=[]
        def capture(context,snapshot):
            if end-limit-1<=snapshot["revision"]<end:
                items.append(valuation.project(context,snapshot,details=False))
        latest = timeline.verified(header,capture=capture)
        if latest["revision"]!=revision:
            conflict("Session changed. Review the current checkpoint.")
        return Performance(items=items[-limit:],more=len(items)>limit)
