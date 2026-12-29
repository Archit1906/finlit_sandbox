"""Cash-basis settlements. Carried dues retain their original period and price."""
from decimal import Decimal

from app.engines.monthly import inr

CLASSES = ("essential", "discretionary")


def active(item, period):
    return item["active"] and item["start"] <= period <= (item["end"] or period)


def configure(setup, data, command):
    data["income_type"] = command.income_type
    existing = {item["id"]: item for item in data["schedule"]}
    if not command.item:
        if command.item_id or command.confirm_additional:
            raise ValueError("Missing item")
        return
    key = str(command.item_id or command.key)
    if bool(command.item_id) != (key in existing):
        raise ValueError("Schedule identity changed")
    item = command.item.model_dump()
    total = data["clock"]["total_periods"]
    if (not item["name"].strip() or Decimal(item["amount"]) <= 0 or
            not item["start"] <= (item["end"] or total) <= total or
            (item["allocation"] == "additional") != command.confirm_additional):
        raise ValueError("Check period, amount and confirmation")
    revision = data["revision"]
    existing[key] = dict(item, id=key, created_revision=existing.get(key, {}).get("created_revision", revision),
                         updated_revision=revision)
    if len(existing) > 64:
        raise ValueError("Schedule limit")
    # Allocations can only increase at an effective start.
    for period in {i["start"] for i in existing.values()}:
        for kind in CLASSES:
            included = sum(Decimal(i["amount"]) for i in existing.values()
                           if i["allocation"] == "included" and i["classification"] == kind and active(i, period))
            if included > Decimal(setup[kind]):
                raise ValueError("Included items exceed profile total")
    data["schedule"] = list(existing.values())


def charges(setup, snapshot, month):
    period = month.plan.closing.completed_periods
    remaining = {kind: Decimal(setup[kind]) for kind in CLASSES}
    for item in snapshot["schedule"]:
        if not active(item, period):
            continue
        kind = item["classification"]
        if item["allocation"] == "included":
            remaining[kind] -= Decimal(item["amount"])
        yield dict(source=item["id"], name=item["name"], category=item["category"],
                   classification=kind, allocation=item["allocation"], due_period=period,
                   amount=inr(month.payable(item["amount"], item["indexed"])))
    for kind, base in remaining.items():
        yield dict(source="profile-" + kind, name=kind.capitalize() + " baseline", category="other",
                   classification=kind, allocation="baseline", due_period=period,
                   amount=inr(month.payable(inr(base), True)))


def settle(setup, snapshot, month, before_optional=None):
    current = list(charges(setup, snapshot, month))
    due = snapshot["arrears"] + current
    totals = dict(essential=Decimal(0), discretionary=Decimal(0), recurring=Decimal(0),
                  scheduled=sum((Decimal(i["amount"]) for i in current), Decimal(0)),
                  paid=Decimal(0), skipped=Decimal(0))
    unpaid = Decimal(0)
    blocked = False
    rows = []
    for item in sorted(due, key=lambda i: (CLASSES.index(i["classification"]), i["due_period"], i["source"])):
        kind = item["classification"]
        if kind == "discretionary" and before_optional:
            blocked = before_optional()
            before_optional = None
        amount = Decimal(item["amount"])
        essential = kind == "essential"
        paid = min(amount, month.available) if essential or (not blocked and amount <= month.available) else Decimal(0)
        skipped = Decimal(0) if essential else amount - paid
        rest = amount - paid - skipped
        source = f"{item['due_period']}/{item['source']}"
        posting = month.post(kind + "_expense", source, paid)
        rows.append(dict(item, paid=inr(paid), unpaid=inr(rest), skipped=inr(skipped), posting=posting))
        totals[kind] += paid
        totals["paid"] += paid
        totals["skipped"] += skipped
        if item["allocation"] != "baseline":
            totals["recurring"] += paid
        unpaid += rest
    prior = snapshot["month"]
    cumulative = {k: inr(v + (Decimal(prior["cumulative"][k]) if prior else 0)) for k, v in totals.items()}
    if Decimal(cumulative["scheduled"]) != Decimal(cumulative["paid"]) + Decimal(cumulative["skipped"]) + unpaid:
        raise ValueError("Expense reconciliation failed")
    return dict({k: inr(v) for k, v in totals.items()}, expenses=rows, cumulative=cumulative, outstanding=inr(unpaid))


def outstanding(statement):
    for row in statement["expenses"]:
        if Decimal(row["unpaid"]):
            yield dict({k: row[k] for k in ("source", "due_period", "name", "category", "classification",
                                             "allocation")}, amount=row["unpaid"])
