from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

import pytest
from sqlalchemy import text

from app.repositories import simulations as repo
from app.schemas.simulations import Advance
from test_identity import app, browser, login
from test_profiles import key, root, setup, change
from test_simulations import base, cmd, internal, opening, read, saved


def session(app, days=31, **amounts):
    c = browser(app)
    user, token = login(c)
    data = dict(setup, savings="100000", income="50000", essential="25000",
                discretionary="10000", duration_days=days)
    data.update(amounts)
    profile = c.post(root, json=dict(key=key(), setup=data))
    profile.raise_for_status()
    body = dict(opening(profile.json()["id"]), start_date="2028-01-01")
    result = c.post(base, json=body)
    result.raise_for_status()
    return c, base + "/" + result.json()["id"], token, user


def start(c, path, revision=0):
    for i, action in enumerate(("prepare", "start"), revision):
        c.post(path, json=cmd(action, i)).raise_for_status()
    return read(c, path)


def advance(detail):
    return cmd("advance", detail["revision"], ledger_cursor=detail["checkpoint"]["ledger_cursor"])


@pytest.mark.parametrize("data,expected", [
    ({}, ("115000.00", "0.00", "0.00")),
    (dict(savings="0", income="10000", essential="15000", discretionary="5000"),
     ("0.00", "5000.00", "5000.00")),
    (dict(savings="0", income="0", essential="0", discretionary="0", debt="0"),
     ("0.00", "0.00", "0.00")),
    (dict(days=1, savings="0", income="31", essential="0", discretionary="0"),
     ("1.00", "0.00", "0.00")),
])
def test_atomic_period(app, data, expected):
    c, path, token, user = session(app, **data)
    before = start(c, path)
    command = Advance(**advance(before))
    receipt = internal(app, token, path, command)
    assert receipt == internal(app, token, path, command)
    second = browser(app)
    login(second, user)
    end = read(second, path)
    assert end["state"] == "completed" and end["digest"] == receipt["digest"]
    assert end["checkpoint"]["month"] == receipt["month"]
    assert tuple(receipt["month"][k] for k in ("closing", "outstanding", "skipped")) == expected
    assert read(c, path + "?through=2") == before
    assert read(c, "/api/v1/account/wallets") == []


def config(revision=0, **item):
    row = dict(name="Rent", category="rent", classification="essential", amount="100",
               start=1, end=None, active=True, indexed=False, allocation="included")
    row.update(item)
    return cmd("configure", revision, income_type="salary", item=row,
               confirm_additional=row["allocation"] == "additional")


def post(c, path, body):
    result = c.post(path, json=body)
    result.raise_for_status()
    return result.json()


def test_schedule_carry_freeze_history(app):
    c, path, _, _ = session(app, days=61, savings="0", income="200", essential="100", discretionary="0")
    assert c.post(path, json=config(amount="101")).status_code == 422
    assert c.post(path, json=config(start=4)).status_code == 422
    extra = config(end=1, allocation="additional", amount="250")
    assert c.post(path, json=dict(extra, confirm_additional=False)).status_code == 422
    post(c, path, extra)
    assert post(c, path, extra)["revision"] == 1
    included = config(1)
    post(c, path, included)
    assert c.post(path, json=config(2)).status_code == 422
    post(c, path, config(2, active=False, amount="700"))
    before = start(c, path, 3)
    assert c.post(path, json=config(5)).status_code == 422
    profile = root + "/" + before["profile_id"]
    post(c, profile, change("edit", setup={**setup, "income": "1"}))
    preview = read(c, path + "/preview?revision=5")
    assert read(c, path) == before
    assert preview["scheduled"] == "350.00" and preview["outstanding"] == "150.00"
    assert preview["income_type"] == "salary"
    first = post(c, path, advance(before))
    assert first["month"] == preview
    second = post(c, path, advance(read(c, path)))
    assert second["month"]["scheduled"] == "100.00"
    assert second["month"]["expenses"][0]["due_period"] == 1
    assert second["month"]["outstanding"] == "50.00"
    assert second["month"]["cumulative"]["paid"] == "400.00"
    assert second["month"]["cumulative_income"] == "400.00"
    last = post(c, path, advance(read(c, path)))
    assert last["month"]["scheduled"] == "3.23"
    assert last["month"]["income"] == "6.45"
    assert last["month"]["outstanding"] == "46.78"
    assert read(c, path + "/months?limit=2") == [last, second]
    assert read(c, path + "/months?before=2") == [first]
    assert read(c, path + "?through=6")["checkpoint"]["month"] == preview
    assert c.post(path, json=advance(read(c, path))).status_code == 409


def test_index_and_settlement(app):
    c, path, *_ = session(app, days=60, savings="0", income="2000", essential="1000", discretionary="10")
    post(c, path, config(amount="1500", end=1, allocation="additional"))
    post(c, path, config(1, amount="400"))
    post(c, path, config(2, amount="200", indexed=True))
    first = post(c, path, advance(start(c, path, 3)))["month"]
    assert first["outstanding"] == "500.00" and first["skipped"] == "10.00"
    second = post(c, path, advance(read(c, path)))["month"]
    assert second["price_index"] == "1.003273739782198864"
    assert second["essential"] == "1501.96" and second["discretionary"] == "10.03"
    assert second["outstanding"] == "0.00" and second["closing"] == "488.01"
    assert second["cumulative"]["scheduled"] == "3521.99"
    assert second["cumulative"]["paid"] == "3511.99"


def test_concurrent_advance_and_access(app):
    c, path, *_ = session(app, days=60)
    before = start(c, path)
    body = advance(before)
    other = browser(app)
    assert other.get(path + "/months").status_code == 401
    login(other)
    assert other.post(path, json=body).status_code == 404
    assert other.get(path + "/preview?revision=2").status_code == 404
    assert c.post(path, json=body, headers={"x-finlit-context": key()}).status_code == 409
    assert c.post(path, json=dict(body, closing="10")).status_code == 422
    assert c.post(path, json=dict(body, ledger_cursor=99)).status_code == 409
    post(c, path, cmd("pause", 2))
    assert c.post(path, json=advance(read(c, path))).status_code == 409
    post(c, path, cmd("resume", 3))
    assert c.post(path, json=body).status_code == 409
    body = advance(read(c, path))
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda _: post(c, path, body), range(4)))
        assert all(r == results[0] for r in results)
        assert results[0]["month"]["closing"] == "115000.00"
        assert c.post(path, json=dict(body, revision=5)).status_code == 409
        current = read(c, path)
        assert sorted(pool.map(lambda _: c.post(path, json=advance(current)).status_code, range(2))) == [200, 409]
    assert post(c, path, body) == results[0]
    assert len(read(c, path + "/months")) == 2


@pytest.mark.parametrize("amounts", [{}, {"savings": "1", "income": "10000", "essential": "15000"}])
def test_rollback_and_drift(app, monkeypatch, amounts):
    c, path, *_ = session(app, **amounts)
    before = start(c, path)
    body = advance(before)
    with monkeypatch.context() as patch:
        def fail(*args):
            raise RuntimeError("after payments")
        patch.setattr(repo, "append", fail)
        with pytest.raises(RuntimeError, match="after payments"):
            post(c, path, body)
    assert read(c, path) == before and read(c, path+"/months") == []
    with app.state.engine.begin() as db:
        db.execute(text("UPDATE ledger_balances SET balance=balance+1 WHERE book_id=:id AND account='available'"),
                   dict(id=before["book_id"]))
    assert c.post(path, json=body).status_code == 409


@pytest.mark.parametrize("saved", ["legacy", "clock"], indirect=True)
def test_no_upgrade(saved):
    c, path, *_ = saved
    before = start(c, path)
    assert c.post(path, json=advance(before)).status_code == 409
    assert c.get(path + "/preview?revision=2").status_code == 409
    assert read(c, path) == before


def test_three_year_replay(app):
    c, path, *_ = session(app, days=1096)
    before = start(c, path)
    revision = before["revision"]
    cursor = before["checkpoint"]["ledger_cursor"]
    then = perf_counter()
    for i in range(1, 37):
        receipt = post(c, path, cmd("advance", revision, ledger_cursor=cursor))
        assert receipt["month"]["period"] == i
        revision, cursor = receipt["revision"], receipt["ledger_cursor"]
        if i in (12, 36):
            print(f"{i} cumulative months {perf_counter()-then:.3f}s")
    assert read(c, path)["state"] == "completed"
    assert read(c, path + "/months?limit=1")[0]["month"]["cumulative_income"] == "1800000.00"


def test_fork_with_hold_and_decision(app):
    from uuid import uuid4
    from app.schemas.simulations import Require

    c, path, token, _ = session(app, days=60, savings="100", income="0", essential="60", discretionary="0")
    start(c, path)
    post(c, path, advance(read(c, path)))
    decision = key()
    def reserve(ledger, book, purpose):
        ledger.reserve(book, purpose, amount="30", commodity="INR", key=uuid4(), tick=1, revision=3)

    internal(app, token, path, Require(**cmd("require", 3, decision=dict(id=decision, options=["a", "b"]),
                                             obligations=[])), reserve)
    pending = read(c, path)
    assert c.post(path, json=advance(pending)).status_code == 409
    assert c.get(path + "/preview?revision=4").status_code == 409
    post(c, path, cmd("choose", 4, decision_id=decision, choice="a"))
    parent = read(c, path)
    child = base + "/" + post(c, path, cmd("fork", 5, decision_id=decision, checkpoint=4, alternative="b"))["id"]
    post(c, child, cmd("resume", 0))
    receipt = post(c, child, advance(read(c, child)))
    assert receipt["month"]["opening"] == receipt["month"]["paid"] == "10.00"
    assert receipt["month"]["outstanding"] == "50.20"
    assert len(read(c, child+"/months")) == 2
    assert read(c, child)["checkpoint"]["reservations"] == pending["checkpoint"]["reservations"]
    assert read(c, path) == parent


def test_recurring_update_and_reconstruction(app, monkeypatch):
    c, path, *_ = session(app)
    bill = config()
    post(c, path, bill)
    revised = dict(config(1, amount="500", category="electricity"), item_id=bill["key"])
    post(c, path, revised)
    detail = start(c, path, 2)
    item, = detail["checkpoint"]["schedule"]
    assert (item["id"], item["created_revision"], item["updated_revision"]) == (bill["key"], 1, 2)
    receipt = post(c, path, advance(detail))
    assert receipt["month"]["recurring"] == "500.00"
    assert receipt["month"]["closing"] == "115000.00"
    history = repo.history
    def drift(*args):
        rows = history(*args)
        rows[-1]["snapshot"]["month"]["closing"] = "115000.01"
        return rows
    monkeypatch.setattr(repo, "history", drift)
    assert c.get(path).status_code == c.get(path+"/months").status_code == 409


def test_order_and_discretionary_are_per_bill(app):
    c, path, *_ = session(app, savings="0", debt="0", essential="0", income="5", discretionary="0")
    ids = ["11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"]
    for n, amount in enumerate(["5", "7"]):
        bill = config(n, amount=amount, allocation="additional", classification="discretionary")
        post(c, path, dict(bill, key=ids[1-n]))
    receipt = post(c, path, advance(start(c, path, 2)))
    month = receipt["month"]
    discretionary = [i for i in month["expenses"] if i["allocation"] == "additional"]
    assert [row["source"] for row in discretionary] == ids
    assert discretionary[0]["skipped"] == "7.00" and discretionary[1]["paid"] == "5.00"
    assert month["closing"] == month["outstanding"] == "0.00"
