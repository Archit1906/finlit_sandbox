from datetime import date, timedelta
from decimal import Decimal, localcontext
from uuid import UUID

import pytest

from app.engines.clock import calendar_at, monthly_factor, preview
from app.repositories import simulations as repo
from app.schemas.simulations import ClockCheckpoint
from test_identity import app
from test_simulations import base, cmd, opening, read, saved


@pytest.mark.parametrize("start,days,dates", [
    ("2023-01-31", 60, ["2023-02-28", "2023-03-31", "2023-04-01"]),
    ("2024-01-31", 60, ["2024-02-29", "2024-03-31"]),
    ("2024-01-30", 60, ["2024-02-29", "2024-03-30"]),
    ("2023-12-31", 61, ["2024-01-31", "2024-02-29", "2024-03-01"]),
    ("2024-02-29", 30, ["2024-03-29", "2024-03-30"]),
    ("2100-01-31", 28, ["2100-02-28"]),
    ("9999-12-30", 1, ["9999-12-31"]),
])
def test_boundaries(start, days, dates):
    start = date.fromisoformat(start)
    state = calendar_at(start, days)
    assert state.progress_percent == "0.00" and state.total_periods == len(dates)
    assert state.current_date == start
    for index, expected in enumerate(dates, 1):
        assert state.current_period == index and state.next_boundary.isoformat() == expected
        assert state.next_boundary > state.current_date
        state = calendar_at(start, days, index)
        assert state.current_date.isoformat() == expected
        assert state.completed_periods + state.remaining_periods == len(dates)
    assert state.current_date == state.end_exclusive == start + timedelta(days=days)
    assert state.next_boundary is state.current_period is None
    assert state.progress_percent == "100.00"
    with pytest.raises(ValueError):
        calendar_at(start, days, len(dates) + 1)


def test_long_range_and_validation():
    start = date(2024, 2, 29)
    assert calendar_at(start, 36500, 12).current_date == date(2025, 2, 28)
    assert calendar_at(start, 36500, 48).current_date == date(2028, 2, 29)
    assert calendar_at(start, 90, 1).progress_percent == "33.33"
    for args in [(start, 0), (start, True), (start, 36501), (date.max, 1), (start, 1, -1)]:
        with pytest.raises(ValueError):
            calendar_at(*args)


def test_inflation_precision():
    monthly_factor.cache_clear()
    with localcontext() as ctx:
        ctx.prec = 5
        factor = monthly_factor("4.00")
        assert factor == Decimal("1.003273739782198864")
    assert abs(factor ** 12 - Decimal("1.04")) < Decimal("1e-17")
    assert monthly_factor("0") == 1
    for rate in (4.0, "4.001", "-100", "NaN", "4e0", "Infinity"):
        with pytest.raises(ValueError):
            monthly_factor(rate)


@pytest.mark.parametrize("saved", ["clock"], indirect=True)
def test_clock_is_verified_and_never_publicly_advanced(saved, monkeypatch):
    c, path, profile, *_ = saved
    initial = read(c, path)
    invalid = opening(profile)
    assert c.post(base, json={**invalid, "start_date": "9999-12-31"}).status_code == 422
    assert c.post(base, json={**invalid, "annual_percent": "6"}).status_code == 422
    for i, action in enumerate(("prepare", "start", "pause", "resume")):
        request = cmd(action, i)
        assert c.post(path, json=request).json() == c.post(path, json=request).json()
        current = read(c, path)
        assert current["revision"] == i + 1
        for field in ("clock", "ledger_cursor", "balances", "random_state", "versions"):
            assert current["checkpoint"][field] == initial["checkpoint"][field]
    for action in ("advance", "complete", "month"):
        assert c.post(path, json=cmd(action, 4)).status_code == 422
    snapshot = ClockCheckpoint.model_validate(current["checkpoint"])
    session = UUID(current["id"])
    plan = preview(session, snapshot, 4)
    assert plan == preview(session, snapshot, 4)
    assert plan.closing.current_date == date(2028, 3, 29)
    assert plan.closing.remaining_periods == 1
    def at_boundary(clock):
        return snapshot.model_copy(update={"clock": clock, "period": clock.completed_periods,
                                           "current_date": clock.current_date})

    final = preview(session, at_boundary(plan.closing), 4)
    assert final.closing.current_date == date(2028, 3, 30)
    assert final.closing.progress_percent == "100.00"
    with pytest.raises(ValueError):
        preview(session, at_boundary(final.closing), 4)
    with pytest.raises(ValueError):
        preview(session, snapshot.model_copy(update={"period": 1}), 4)
    assert plan.opening.monthly_factor == "1.003273739782198864"
    assert plan.stages[-3:] == ("health", "close", "checkpoint")
    assert read(c, path) == current and read(c, path+"?through=0") == initial
    for status in ("created", "ready", "paused", "completed", "archived", "decision_required"):
        with pytest.raises(ValueError):
            preview(session, snapshot.model_copy(update={"state": status}), 4)
    with pytest.raises(ValueError):
        preview(session, snapshot, 3)
    original = repo.history

    def corrupt(*args):
        rows = original(*args)
        rows[0]["snapshot"]["clock"]["remaining_periods"] = 0
        return rows

    monkeypatch.setattr(repo, "history", corrupt)
    assert c.get(path).status_code == 409
    assert c.post(path, json=cmd("pause", 4)).status_code == 409


@pytest.mark.parametrize("saved", ["legacy"], indirect=True)
def test_v1_remains_lifecycle_only(saved):
    c, path, *_ = saved
    opening_view = read(c, path)
    assert "clock" not in opening_view["checkpoint"]
    for rev, action in enumerate(("prepare", "start", "pause", "resume")):
        c.post(path, json=cmd(action, rev)).raise_for_status()
    latest = read(c, path)
    assert latest["checkpoint"]["versions"]["engine"] == "life-session-v1"
    assert "clock" not in latest["checkpoint"]
    assert read(c, path+"?through=0") == opening_view
