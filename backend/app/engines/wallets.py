"""Derive virtual accounts from verified journal values. No parallel balance store."""
from decimal import Decimal

from app.engines import ledger, quotes

CASH = {"bank": "available", "savings": "savings", "emergency": "emergency", "investment_cash": "investment_cash"}
TRADING = {"integrated_stocks": "stocks", "integrated_crypto": "crypto"}
ZERO = ledger.ZERO


def belongs(kind, unit, account):
    if kind in TRADING:
        return ledger.MARKET.get(unit) == TRADING[kind] and account in ("available", "held")
    if unit != "INR":
        return False
    if kind == "bank":
        return account in ("available", "held")
    return account == ("principal" if kind == "liability" else CASH[kind])


def positions(balances, marks):
    return [dict(mark, available=format(balances.get((mark["commodity"], "available"), ZERO), "f"),
                 reserved=format(balances.get((mark["commodity"], "held"), ZERO), "f")) for mark in marks]


def summary(balances, marks, worth):
    def cash(bucket):
        return balances.get(("INR", bucket), ZERO)

    available = sum((cash(bucket) for bucket in CASH.values()), ZERO)
    settled = available + cash("held")
    holdings = sum((Decimal(m["value"]) for m in marks), ZERO)
    liability = cash("principal").copy_negate() or ZERO
    if worth is None or settled + holdings - liability != Decimal(worth):
        raise ValueError("Wallet does not reconcile")
    values = dict(available_cash=available, settled_cash=settled, reserved_cash=cash("held"),
                  savings=cash("savings"), emergency_reserves=cash("emergency"),
                  investment_cash=cash("investment_cash"), investment_holdings=holdings,
                  outstanding_liabilities=liability, net_worth=Decimal(worth))
    return {key: quotes.money(ledger.checked(value, "INR")) for key, value in values.items()}


def practice(view):
    balances = {(line["commodity"], line["account"]): Decimal(line["amount"]) for line in view["balances"]}
    return dict(book_id=view["id"], market=view["purpose"], context="independent_virtual", currency="INR",
                revision=view["revision"], as_of=view["as_of"], journal=view["journal"],
                positions=positions(balances, view["marks"]),
                summary=summary(balances, view["marks"], view["worth"]))


def integrated(state, rows):
    tick = state.entries[-1].command.tick if state.entries else 0
    valuation = state.valuation(tick)
    balances = state.balances
    totals = summary(balances, valuation["marks"], valuation["worth"])
    active = {row["kind"] for row in rows if not row["archived"]}
    for (unit, account), value in balances.items():
        if value and any(belongs(k, unit, account) for k in (*CASH, *TRADING, "liability")):
            if not any(belongs(k, unit, account) for k in active):
                raise ValueError("Funded account unavailable")
    # Historical integrated trading slots could never execute. Keep stored rows untouched.
    fallback = any(r["kind"] == "integrated_crypto" and r["selected"] for r in rows)
    accounts = []
    for row in rows:
        kind = row["kind"]
        if kind == "integrated_crypto":
            continue
        if fallback and kind == "bank":
            row = dict(row, selected=True)
        free = balances.get(("INR", CASH.get(kind)), ZERO)
        held = balances.get(("INR", "held"), ZERO) if kind == "bank" else ZERO
        marks = [m for m in valuation["marks"] if ledger.MARKET[m["commodity"]] == TRADING.get(kind)]
        accounts.append(dict(row, available=quotes.money(free), reserved=quotes.money(held),
                             settled=quotes.money(free + held), positions=positions(balances, marks),
                             trading="unavailable" if kind in TRADING else None,
                             outstanding=totals["outstanding_liabilities"] if kind == "liability" else "0.00"))
    return dict(context="integrated_virtual", currency="INR", accounts=accounts, summary=totals)
