"""Deterministic period planning. No I/O or durable changes in this module."""
from dataclasses import dataclass, field
from datetime import date
from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext
from uuid import UUID, uuid5

from app.engines import clock, ledger
from app.schemas.ledger import Cash, CashTransfer, Money
from app.schemas.simulations import ClockCheckpoint
from pydantic import TypeAdapter

money = TypeAdapter(Money)
# Up to 1,200 powers of a 19-digit multiplier, then INR and day counts.
PRECISION = 23000


def inr(value):
    return format(ledger.checked(value, "INR"), ".2f")


def balance(snapshot, account):
    return next((Decimal(b["amount"]) for b in snapshot["balances"]
                 if b["commodity"] == "INR" and b["account"] == account), Decimal(0))


@dataclass
class Month:
    plan: clock.MonthPlan
    available: Decimal
    actual_days: int
    full_days: int
    index: Decimal
    entries: list[Cash | CashTransfer] = field(default_factory=list)

    def payable(self, raw, indexed=False, factor=Decimal(1)):
        base = Decimal(money.validate_python(raw))
        with localcontext(Context(prec=PRECISION, rounding=ROUND_HALF_EVEN)):
            numerator = base * factor * (self.index if indexed else 1) * self.actual_days
            return ledger.checked((numerator / self.full_days).quantize(ledger.CENT), "INR")

    def post(self, kind, source, value):
        if not value:
            return None
        period = self.plan.closing.completed_periods
        key = uuid5(self.plan.session_id, f"{period}/{kind}/{source}")
        command = Cash(kind=kind, key=key, tick=period, amount=inr(value),
                       revision=self.plan.ledger_cursor + len(self.entries))
        self.available = ledger.checked(self.available + (value if kind in ("income", "borrowing", "refund") else Decimal(0) if kind in ("interest_accrual", "card_purchase") else -value), "INR")
        if self.available < 0:
            raise ValueError("Unavailable cash")
        self.entries.append(command)
        return str(key)


def open_month(header, snapshot, revision, cursor, checkpoint_type=ClockCheckpoint):
    plan = clock.preview(header["id"], checkpoint_type.model_validate(snapshot), revision)
    if cursor != plan.ledger_cursor or plan.book_id != header["book_id"]:
        raise ValueError("Ledger changed")
    opening = plan.opening
    period = plan.closing.completed_periods
    # A last, clipped December 9999 can have a theoretical January 10000 end.
    try:
        full = (clock.anniversary(opening.start_date, period) - opening.current_date).days
    except ValueError:
        full = (date.max - opening.current_date).days + opening.start_date.day
    with localcontext(Context(prec=PRECISION, rounding=ROUND_HALF_EVEN)):
        index = Decimal(opening.monthly_factor) ** (period - 1)
    return Month(plan, balance(snapshot, "available"),
                 (plan.closing.current_date - opening.current_date).days, full, index)


def process(header, snapshot, revision, cursor, expenses, checkpoint_type=ClockCheckpoint):
    """A settlement stage is mandatory, including on zero-expense profiles."""
    month = open_month(header, snapshot, revision, cursor, checkpoint_type)
    opening = month.available
    base = header["setup"]["income"]
    reduced = snapshot.get("reduced_period") == month.plan.closing.completed_periods
    income = month.payable(base, factor=Decimal("0.75") if reduced else Decimal(1))
    receipt = dict(period=month.plan.closing.completed_periods,
                   start=month.plan.opening.current_date.isoformat(),
                   end=month.plan.closing.current_date.isoformat(),
                   days=month.actual_days, full_days=month.full_days,
                   price_index=str(month.index), opening=inr(opening),
                   income=inr(income), income_base=base, income_type=snapshot.get("income_type", "other"),
                   income_key=month.post("income", "profile", income),
                   cumulative_income=inr(Decimal(snapshot.get("cumulative_income", "0")) + income))
    if "recovery" in snapshot:
        receipt["income_loss"] = inr(month.payable(base)-income)
    result = expenses(header["setup"], snapshot, month)
    servicing = Decimal(result.get("scheduled_paid", "0"))
    if opening + income - Decimal(result["paid"]) - servicing != month.available:
        raise ValueError("Unreconciled period")
    receipt.update(result, closing=inr(month.available), net=inr(month.available - opening + servicing))
    return month, receipt
