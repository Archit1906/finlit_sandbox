"""Nominal plans and source-mapped cash comparisons. Never emit ledger commands."""
from decimal import Decimal, localcontext
from uuid import uuid5

from app.engines.monthly import inr
from app.engines.planning import two_places
from app.schemas.profiles import Budget

ZERO = Decimal(0)


def totals(rows, income):
    expenses = sum((Decimal(r["amount"]) for r in rows if r["kind"] == "Expense"), ZERO)
    transfers = sum((Decimal(r["amount"]) for r in rows if r["kind"] == "Transfer"), ZERO)
    allocated = expenses + transfers
    return dict(expenses=inr(expenses), transfers=inr(transfers), allocated=inr(allocated),
                income=inr(income), unallocated=inr(income - allocated), planned_net=inr(income - expenses))


def initial(header):
    plan = header.get("plan") or {}
    rows = [dict(row, id=str(uuid5(header["id"], f"allocation/{index}")), source=None)
            for index, row in enumerate(plan.get("allocations", []))]
    return dict(version=0, effective=1, rows=rows, **totals(rows, Decimal(header["setup"]["income"])))


def update(data, command):
    previous = data["budget"]
    rows = {r["id"]: r for r in previous["rows"]}
    key = str(command.row_id or command.key)
    if bool(command.row_id) != (key in rows):
        raise ValueError("Unknown category")
    if command.allocation is None:
        if not command.row_id:
            raise ValueError("Choose a category")
        del rows[key]
    else:
        item = command.allocation.model_dump()
        sources = ({"essential", "discretionary", "profile-essential", "profile-discretionary",
                    *(r["id"] for r in data["schedule"])} if item["kind"] == "Expense"
                   else {"emergency", "goals", "savings"})
        if item["source"] is not None and item["source"] not in sources:
            raise ValueError("Unknown budget source")
        rows[key] = dict(item, id=key)
    items = list(rows.values())
    Budget(allocations=[{k: r[k] for k in ("category", "kind", "amount")} for r in items], goals=[])
    mapped = [r["source"] for r in items if r["source"]]
    if len(mapped) != len(set(mapped)):
        raise ValueError("Duplicate source")
    data["budget"] = dict(version=data["revision"], effective=data["period"] + 1, rows=items,
                          **totals(items, Decimal(data["assumptions"]["income"])))


def compare(plan, month, statement, transfers=None):
    rows = [dict(r, amount=inr(month.payable(r["amount"]))) for r in plan["rows"]]
    mapped = {row["source"]: row for row in rows if row["source"]}
    actual = {r["id"]: ZERO for r in rows}
    unbudgeted = arrears = ZERO
    assignments = []
    for line in statement["expenses"]:
        paid = Decimal(line["paid"])
        category = mapped.get(line["source"]) or mapped.get(line["classification"])
        if category:
            actual[category["id"]] += paid
        else:
            unbudgeted += paid
        if line["due_period"] < statement["period"]:
            arrears += paid
        assignments.append(category["id"] if category else None)
    if sum(actual.values(), unbudgeted) != Decimal(statement["paid"]):
        raise ValueError("Unreconciled expenses")
    for source, amount in (transfers or {}).items():
        if source in mapped:
            actual[mapped[source]["id"]] = amount
    for row in rows:
        paid = actual[row["id"]]
        planned = Decimal(row["amount"])
        with localcontext() as ctx:
            ctx.prec = 60
            row.update(actual=inr(paid), remaining=inr(planned-paid), over=inr(max(ZERO, paid-planned)),
                       utilization=two_places(paid*100/planned) if planned else None)
    paid = Decimal(statement["paid"])
    summary = totals(rows, Decimal(statement["income"]))
    remaining = Decimal(summary["expenses"]) - paid
    return dict(summary, version=plan["version"], effective=plan["effective"], rows=rows,
                remaining=inr(remaining), over=inr(max(ZERO, -remaining)), unbudgeted=inr(unbudgeted),
                settled_arrears=inr(arrears), current_paid=inr(paid-arrears), assignments=assignments)
