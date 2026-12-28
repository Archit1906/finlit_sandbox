import pytest

from test_identity import app
from test_simulations import saved, read, cmd
from test_cashflow import session, advance, post, start, config


def allocate(rev, category, amount, source, kind="Expense", **kwargs):
    return cmd("budget", rev, allocation=dict(category=category, kind=kind, amount=amount,
                                              source=source), **kwargs)


def test_budget_case_and_version(app):
    c, path, *_ = session(app, days=60, essential="28000")
    initial = read(c, path)["checkpoint"]
    for i, (label, amount, source, kind) in enumerate([
        ("Living", "25000", "essential", "Expense"), ("Fun", "10000", "discretionary", "Expense"),
        ("Travel", "10000", "goals", "Transfer")]):
        post(c, path, allocate(i, label, amount, source, kind))
    before = start(c, path, 3)
    assert before["checkpoint"]["balances"] == initial["balances"]
    first = post(c, path, advance(before))["month"]
    b = first["budget"]
    assert (b["allocated"], b["unallocated"], b["over"], first["net"]) == (
        "45000.00", "5000.00", "3000.00", "12000.00")
    assert b["rows"][0]["utilization"] == "112.00" and b["remaining"] == "-3000.00"
    assert first["closing"] == "112000.00"
    body = allocate(6, "Living", "50000", "essential", row_id=b["rows"][0]["id"])
    assert post(c, path, body) == post(c, path, body)
    detail = read(c, path)
    assert detail["checkpoint"]["budget"]["effective"] == 2
    assert detail["checkpoint"]["budget"]["unallocated"] == "-20000.00"
    second = post(c, path, advance(detail))["month"]
    assert second["budget"]["version"] == 7 and second["essential"] == "28091.66"
    assert read(c, path + "/months")[1]["month"] == first


def test_mapping_and_unbudgeted(app):
    c, path, *_ = session(app, days=1, income="0")
    bill = config(amount="3100")
    post(c, path, bill)
    post(c, path, allocate(1, "Bill", "0", bill["key"]))
    post(c, path, allocate(2, "Needs", "3100", "essential"))
    for source in ("essential", "wrong"):
        assert c.post(path, json=allocate(3, "Duplicate", "5", source)).status_code == 422
    result = post(c, path, advance(start(c, path, 3)))["month"]["budget"]
    assert result["rows"][0]["actual"] == "100.00"
    assert result["rows"][0]["utilization"] is None
    assert result["rows"][1]["actual"] == "706.45"
    assert result["unbudgeted"] == "322.58" and result["unallocated"] == "-100.00"


@pytest.mark.parametrize("saved", ["cashflow"], indirect=True)
def test_v3_unchanged(saved):
    c, path, *_ = saved
    before = start(c, path)
    assert c.post(path, json=allocate(2, "Plan", "1", "essential")).status_code == 422
    first = post(c, path, advance(before))
    assert "budget" not in first["month"]
    assert read(c, path + "/months") == [first]
    assert read(c, path)["checkpoint"]["versions"]["engine"] == "life-session-v3"
