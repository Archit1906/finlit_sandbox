from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from app.engines import clock, ledger, monthly


def fixture(days, start=date(2028, 1, 31), period=0, income="50000"):
    calendar = clock.calendar_at(start, days, period)
    header = dict(id=uuid4(), book_id=uuid4(), setup=dict(income=income))
    snapshot = dict(revision=2, state="running", current_date=calendar.current_date, period=period,
                    ledger_cursor=0, balances=[], reservations=[], pending_decision=None,
                    obligations=[], decisions={}, versions={}, seed="0", random_state={},
                    profile_id=uuid4(), profile_version=1, book_id=header["book_id"], clock=calendar)
    return header, snapshot


def zero(*args):
    return dict(paid="0.00")


@pytest.mark.parametrize("days,period,value,amount,full", [
    (29, 0, "50000", "50000.00", 29), (30, 1, "31", "1.00", 31),
    (1, 0, "0", "0.00", 29), (60, 1, "310", "310.00", 31),
])
def test_income(days, period, value, amount, full):
    header, snapshot = fixture(days, period=period, income=value)
    month, result = monthly.process(header, snapshot, 2, 0, zero)
    assert result["income"] == result["closing"] == amount and result["full_days"] == full
    assert monthly.process(header, snapshot, 2, 0, zero) == (month, result)
    state = ledger.State("life")
    for entry in month.entries:
        assert sum(state.post(entry).legs.values()) == 0
    assert state.balances.get(("INR", "available"), 0) == Decimal(amount)
    assert len(month.entries) == bool(Decimal(amount))


def test_exact_proration_and_guards():
    header, snapshot = fixture(1, date(2028, 4, 1))
    month = monthly.open_month(header, snapshot, 2, 0)
    assert month.payable("0.15") == 0 and month.payable("0.45") == Decimal("0.02")
    for bad in ("1.001", "NaN", 1.25, "-1", "1000000000000000000"):
        with pytest.raises(ValueError):
            month.payable(bad)
    for revision, cursor in [(1, 0), (2, 1)]:
        with pytest.raises(ValueError):
            monthly.open_month(header, snapshot, revision, cursor)
    with pytest.raises(ValueError):
        monthly.process(header, snapshot, 2, 0, lambda *_: dict(paid="1"))
    header, snapshot = fixture(1, date(9999, 12, 28))
    assert monthly.open_month(header, snapshot, 2, 0).full_days == 31
