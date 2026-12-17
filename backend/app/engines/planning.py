"""Pure opening valuations in INR and goal progress in percentage points."""
from decimal import Decimal, ROUND_HALF_EVEN

from app.schemas.planning import Plan, Summary

# Fixed educational valuations in INR, never populated from a practice wallet.
EXAMPLE_HOLDINGS = {"Index funds": "125000", "Equities": "80000",
                    "Fixed deposits": "50000", "Gold": "25000"}


def two_places(value: Decimal) -> str:
    return str(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN))


def summarize(plan: Plan) -> Summary:
    cash = Decimal(plan.savings)
    debt = Decimal(plan.debt)
    assets = EXAMPLE_HOLDINGS if plan.example else {}
    invested = sum(map(Decimal, assets.values()), Decimal(0))
    expenses = sum((Decimal(row.amount) for row in plan.allocations
                    if row.kind == "Expense"), Decimal(0))
    transfers = sum((Decimal(row.amount) for row in plan.allocations
                     if row.kind == "Transfer"), Decimal(0))
    surplus = Decimal(plan.income) - expenses
    progress = []
    for goal in plan.goals:
        target = Decimal(goal.target)
        saved = Decimal(goal.saved)
        progress.append(two_places(saved * 100 / target) if target else None)
    return Summary(
        net_worth=two_places(cash + invested - debt),
        cash=two_places(cash), investments=two_places(invested), debt=two_places(debt),
        expenses=two_places(expenses), transfers=two_places(transfers),
        surplus=two_places(surplus), unallocated=two_places(surplus - transfers),
        progress=progress, assets={"Cash": two_places(cash), **assets},
    )
