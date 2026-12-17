"""Medical bill exercise v1. Signed debits in INR, liabilities credit-normal."""
from decimal import Decimal, ROUND_HALF_EVEN

VERSION = "medical-v1"
BILL = Decimal("40000.00")
METHODS = {"savings": "cash", "sale": "investments", "credit": "card", "loan": "loan"}
DATES = tuple(f"{day:02d} Jul 2026" for day in range(1, 8))


class Blocked(ValueError):
    pass


def amount(value):
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


def opening(cash, investments, debt):
    return {"cash": amount(cash), "investments": amount(investments),
            "existing": amount(-debt), "equity": amount(debt - cash - investments)}


def balances(book):
    debt = -sum((book.get(k, Decimal(0)) for k in ("existing", "card", "loan")), Decimal(0))
    return {"cash": amount(book["cash"]), "investments": amount(book["investments"]),
            "debt": amount(abs(debt)), "worth": amount(book["cash"] + book["investments"] - debt)}


def apply(book, postings):
    if sum(map(Decimal, postings.values())) != 0:
        raise ValueError("Unbalanced entry")
    updated = book.copy()
    for key, value in postings.items():
        updated[key] = updated.get(key, Decimal(0)) + Decimal(value)
    if min(updated["cash"], updated["investments"]) < 0:
        raise Blocked("Insufficient funds")
    return updated


def payment(action):
    return {"medical": amount(BILL), METHODS[action]: amount(-BILL)}


def propose(state, action):
    if state["status"] == "Complete":
        raise Blocked("This exercise is complete.")
    if state["status"] == "Decision required":
        if action not in state["previews"] or not state["previews"][action]:
            raise Blocked("Choose an available payment before advancing.")
        return payment(action)
    if action != "advance":
        raise Blocked("No decision is pending.")
    return {}


def replay(entries):
    book, history, day, decision = {}, [], 0, None
    for entry in entries:
        action = entry["action"]
        if action == "advance":
            day += 1
        elif action != "open":
            decision = action
        book = apply(book, entry["postings"])
        history.append({"date": DATES[day], "action": action, "balances": balances(book)})
    previews = {}
    if day == 2 and not decision:
        for method in METHODS:
            try:
                previews[method] = balances(apply(book, payment(method)))
            except Blocked:
                previews[method] = None
    return {"date": DATES[day], "revision": len(history) - 1,
            "status": "Decision required" if previews else "Complete" if day == 6 else "Paused",
            "history": history, "balances": balances(book), "previews": previews}
