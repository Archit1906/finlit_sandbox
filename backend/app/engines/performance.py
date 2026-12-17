"""Weighted average allocation using settled INR and precise units."""
from decimal import Decimal as D
from app.engines.quotes import money


def performance(quotes, fills):
    realized = unrealized = invested = D(0)
    for row in quotes:
        quantity = basis = gain = D(0)
        for fill in fills:
            if fill["symbol"] != row["symbol"]:
                continue
            size, total = D(fill["quantity"]), D(fill["total"])
            if fill["side"] == "Buy":
                quantity += size
                basis += total
            else:
                allocated = basis if size == quantity else D(money(basis * size / quantity))
                quantity -= size
                basis -= allocated
                gain += total - allocated
                fill["realized"] = money(total - allocated)
        if quantity != D(row["free"]) + D(row["held"]):
            raise ValueError("Position reconciliation failed")
        floating = D(row["value"]) - basis
        row.update(basis=money(basis), averageCost=money(basis / quantity) if quantity else None,
                   realized=money(gain), unrealized=money(floating))
        realized += gain
        unrealized += floating
        invested += basis
    return dict(realized=money(realized), unrealized=money(unrealized), invested=money(invested))
