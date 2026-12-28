"""Pure calendar and inflation rules. No financial writes or elapsed wall time."""
import re
from calendar import monthrange
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Context, Decimal, ROUND_HALF_EVEN, localcontext
from functools import lru_cache
from uuid import UUID

from app.schemas.simulations import Clock

CLOCK = "anniversary-v1"
INFLATION = "effective-annual-v1"
ANNUAL_PERCENT = "4.00"
STAGES = ("freeze", "income", "budget", "expenses", "recurring_bills", "debt",
          "savings", "valuation", "inflation", "events", "decisions", "reconcile",
          "health", "close", "checkpoint")


@lru_cache(maxsize=16)
def monthly_factor(percent: str) -> Decimal:
    """Return a multiplier, not a percentage. The live assumption is version-pinned."""
    if not isinstance(percent, str) or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,2})(?:[.][0-9]{1,2})?", percent):
        raise ValueError("Expected a decimal annual percentage")
    with localcontext(Context(prec=60, rounding=ROUND_HALF_EVEN)):
        annual = Decimal(percent) / 100
        if annual <= -1:
            raise ValueError("Annual rate must exceed -100 percent")
        return ((1 + annual) ** (Decimal(1) / 12)).quantize(Decimal("1e-18"))


def anniversary(start: date, months: int) -> date:
    year, month = divmod(start.year * 12 + start.month - 1 + months, 12)
    return date(year, month + 1, min(start.day, monthrange(year, month + 1)[1]))


def calendar_at(start: date, days: int, completed: int = 0) -> Clock:
    if type(start) is not date or type(days) is not int or not 1 <= days <= 36500:
        raise ValueError("Invalid date or duration")
    try:
        end = start + timedelta(days=days)
    except OverflowError as exc:
        raise ValueError("End outside calendar") from exc
    distance = (end.year - start.year) * 12 + end.month - start.month
    total = distance + int(anniversary(start, distance) < end)
    if type(completed) is not int or not 0 <= completed <= total:
        raise ValueError("Invalid number of closed periods")

    def boundary(index):
        # Avoid even constructing an anniversary beyond year 9999.
        return end if index == total else anniversary(start, index)

    remaining = total - completed
    with localcontext(Context(prec=60, rounding=ROUND_HALF_EVEN)):
        percent = (Decimal(completed) * 100 / total).quantize(Decimal("0.01"))
    return Clock(start_date=start, end_exclusive=end, duration_days=days,
                 current_date=boundary(completed), current_period=completed + 1 if remaining else None,
                 next_boundary=boundary(completed + 1) if remaining else None,
                 completed_periods=completed, remaining_periods=remaining, total_periods=total,
                 progress_percent=str(percent), annual_percent=ANNUAL_PERCENT,
                 monthly_factor=str(monthly_factor(ANNUAL_PERCENT)))


@dataclass(frozen=True)
class MonthPlan:
    """Internal preview only. A future processor must close all stages before committing."""
    session_id: UUID
    book_id: UUID
    expected_revision: int
    ledger_cursor: int
    opening: Clock
    closing: Clock
    stages: tuple[str, ...] = STAGES


def preview(session_id: UUID, checkpoint, expected_revision: int) -> MonthPlan:
    if (checkpoint.state != "running" or checkpoint.pending_decision is not None
            or type(expected_revision) is not int or checkpoint.revision != expected_revision):
        raise ValueError("Session cannot advance")
    current = getattr(checkpoint, "clock", None)
    if (current is None or current.remaining_periods == 0
            or current != calendar_at(current.start_date, current.duration_days, checkpoint.period)
            or checkpoint.current_date != current.current_date):
        raise ValueError("Clock unavailable or inconsistent")
    return MonthPlan(session_id, checkpoint.book_id, expected_revision, checkpoint.ledger_cursor,
                     current, calendar_at(current.start_date, current.duration_days, checkpoint.period + 1))
