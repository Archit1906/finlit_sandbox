"""Reproduce original events without importing or writing to either journal."""
from decimal import Decimal

from app.engines import ledger, life, markets, quotes
from app.schemas.markets import Command


def check(condition):
    if not condition:
        raise ValueError("Legacy journal mismatch")


def lines(values):
    return [dict(commodity=u, account=a, amount=format(v, "f")) for (u, a), v in sorted(values.items())]


def medical(rows, history):
    balances = {}
    for i, row in enumerate(rows):
        action, posted = row["action"], row["postings"]
        check(i == row["revision"] and all(isinstance(v, str) for v in posted.values()))
        if not i:
            debt = -Decimal(posted["existing"])
            check(action == "open" and debt >= 0)
            expected = life.opening(Decimal(posted["cash"]), Decimal(posted["investments"]), debt)
        else:
            expected = life.propose(life.replay(rows[:i]), action)
        check(posted == expected)
        legs = {("INR", "available" if a == "cash" else a): Decimal(v) for a, v in posted.items()}
        balances = ledger.apply(balances, legs)
        yield dict(revision=i, request_id=row["request_id"], kind=action,
                   time=history[i]["date"], postings=lines(legs)), balances


def practice(market, rows):
    book = markets.Book(market)
    balances = {}
    # Revision zero is implicit. A reset already includes its own seed transfer.
    for i in range(len(rows) + 1):
        kind, key = "opening", None
        if i:
            row = rows[i-1]
            cmd = Command.model_validate(row["command"])
            kind, key = cmd.action, cmd.key
            check(kind != "preview" and row["revision"] == i and cmd.revision == i-1 and key == row["command_id"])
            book.apply(cmd, i)
            check(book.postings == row["postings"])
        postings = []
        for unit, source, target, raw in book.postings:
            value = Decimal(raw)
            if ledger.places(unit) == 0 and value == value.to_integral_value():
                value = value.to_integral_value()
            legs = ledger.transfer(unit, bucket(source), bucket(target), value)
            balances = ledger.apply(balances, legs)
            postings.extend(lines(legs))
        check(balances == {(u, bucket(a)): v for (u, a), v in book.balances.items()})
        yield dict(revision=i, request_id=key, kind=kind, time=quotes.stamp(market, book.tick),
                   postings=postings), balances, book


def bucket(account):
    return "available" if account == "free" else account


def adapt(record, rows, through=None, after=-1, limit=100, branch=None, include_marks=False):
    market = record.get("market")
    end = len(rows) if market else len(rows)-1
    if through is not None:
        check(0 <= through <= end)
        end = through
    check(end >= 0)
    journal = []
    pricing = {}
    if market:
        check(record["version"] == quotes.VERSION == "practice-inr-v1")
        for event, balances, book in practice(market, rows[:end]):
            if after < event["revision"] <= after + limit:
                journal.append(event)
        reserved = {}
        for order in book.orders:
            unit = "INR" if order["side"] == "Buy" else order["symbol"]
            reserved[unit] = reserved.get(unit, ledger.ZERO) + Decimal(order["reserved"])
        for unit in set(reserved) | {u for u, _ in balances}:
            check(reserved.get(unit, 0) == balances.get((unit, "held"), 0))
        valuation = ledger.State(market, balances).valuation(book.tick)
        worth = valuation["worth"]
        check(book.snapshot(end)["equity"] == worth)
        if include_marks:
            pricing = dict(as_of=quotes.stamp(market, book.tick), marks=valuation["marks"])
    else:
        check(record["version"] == life.VERSION == "medical-v1")
        prefix = rows[:end+1]
        original = life.replay(prefix)
        for event, balances in medical(prefix, original["history"]):
            if after < event["revision"] <= after + limit:
                journal.append(event)
            cash = balances["INR", "available"]
            assets = balances["INR", "investments"]
            debt = -sum(balances.get(("INR", a), ledger.ZERO) for a in ("existing", "card", "loan"))
            worth = life.amount(cash + assets - debt)
            check(original["history"][event["revision"]]["balances"] == dict(
                cash=life.amount(cash), investments=life.amount(assets), debt=life.amount(debt), worth=worth))
    return dict(id=record["id"], purpose=market or ("branch" if branch else "life"),
                parent_id=branch["parent"] if branch else None,
                fork_revision=branch["fork_revision"] if branch else None,
                source_version=record["version"], ledger_version=ledger.VERSION, currency="INR",
                revision=end, balances=lines(balances), worth=worth, journal=journal, **pricing)
