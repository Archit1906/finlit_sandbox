from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import text

from app.repositories import simulations as repo
from test_budgets import allocate
from test_cashflow import advance, post, session, start
from test_identity import app, browser, login
from test_profiles import key
from test_simulations import cmd, read


def reserve(rev, monthly="5000", general="0", target="50000", months=None):
    return cmd("reserve_plan", rev, monthly=monthly, general=general, months=months, target=target)


def goal(rev, name="Travel", target="50000", monthly="7000", priority=1, **kwargs):
    return cmd("goal", rev, name=name, target=target, monthly=monthly, priority=priority,
               deadline="2028-01-25", status="active", **kwargs)


def move(detail, amount, bucket="goals", direction="deposit", goal_id=None):
    return cmd("move", detail["revision"], ledger_cursor=detail["checkpoint"]["ledger_cursor"],
               amount=amount, bucket=bucket, direction=direction, goal_id=goal_id, confirmed=True)


def transfer(c, path, *args, **kwargs):
    body = move(read(c, path), *args, **kwargs)
    assert post(c, path, body) == post(c, path, body)
    return read(c, path)["checkpoint"]["funds"]


@pytest.mark.parametrize("expenses,bank,saved,net", [
    ("25000","103000.00","7000.00","115000.00"),
    ("34000","100000.00","1000.00","106000.00"),
    ("45000","95000.00","0.00","95000.00"),
])
def test_surplus_and_withdrawal(app, expenses, bank, saved, net):
    c, path, *_ = session(app, days=60, essential=expenses, debt="0")
    post(c, path, reserve(0, target=None, months=3))
    body = goal(1)
    post(c, path, body)
    post(c, path, allocate(2, "Holiday", "7000", "goals", "Transfer"))
    initial = start(c, path, 3)
    preview = read(c, path+"/preview?revision=5")
    assert read(c, path) == initial
    request = advance(initial)
    result = post(c, path, request)
    assert post(c, path, request) == result
    assert result["month"] == preview
    funds = preview["funds"]
    assert funds["bank"] == bank and funds["savings"] == funds["earmarked"] == saved
    assert funds["settled"] == funds["net_worth"] == net
    assert preview["budget"]["rows"][0]["actual"] == saved
    assert funds["goals"][0]["overdue"]
    if expenses == "25000":
        assert funds["emergency"]["balance"] == "5000.00"
        assert funds["emergency"]["target"] == "75000.00"
        assert preview["net"] == "15000.00" and preview["paid"] == "35000.00"
        after = transfer(c, path, "2000", direction="withdraw", goal_id=body["key"])
        assert after["bank"] == "105000.00" and after["earmarked"] == "5000.00"
        assert after["net_worth"] == net
        assert read(c, path+"/months") == [result]
        assert len(read(c, path+"/savings")) == 3
    if expenses == "34000":
        assert funds["emergency"]["balance"] == "5000.00"
    if expenses == "45000":
        assert not preview["movements"]


def test_priority_caps_and_general(app):
    c, path, *_ = session(app, debt="0")
    post(c, path, reserve(0, general="8000", target="3000"))
    for i, prefix in enumerate(("3","2","1")):
        post(c, path, dict(goal(i+1, name=prefix, target="4000", priority=2 if prefix=="1" else 1),
                           key=prefix*8+"-1111-4111-8111-111111111111"))
    result = post(c, path, advance(start(c, path, 4)))["month"]
    assert [r["label"] for r in result["movements"]] == ["emergency", "2", "3", "1"]
    assert result["funds"]["unallocated"] == "0.00"
    assert all(g["status"] == "completed" for g in result["funds"]["goals"])
    assert result["funds"]["savings"] == "12000.00"
    assert read(c,path)["state"] == "completed"
    assert c.post(path, json=move(read(c,path),"1","savings")).status_code == 409


def test_manual_isolation_archive_and_partial(app):
    c, path, *_ = session(app, days=1, debt="250")
    post(c,path,reserve(0, monthly="31", general="62"))
    a, b = goal(1,target="100"), goal(2,name="Home")
    for body in (a,b):
        post(c,path,body)
    post(c,path,cmd("pause",start(c,path,3)["revision"]))
    funds = transfer(c,path,"100",goal_id=a["key"])
    assert funds["goals"][0]["status"] == "completed"
    assert funds["net_worth"] == "99750.00"
    current = read(c,path)
    for bucket, handle in (("goals", b["key"]),("goals",key()),("savings",None),("emergency",None)):
        assert c.post(path,json=move(current,"1",bucket,"withdraw",handle)).status_code == 409
    archive = dict(goal(current["revision"],goal_id=a["key"]),status="archived")
    assert c.post(path,json=archive).status_code == 422
    funds = transfer(c,path,"100",direction="withdraw",goal_id=a["key"])
    assert funds["goals"][0]["status"] == "active"
    post(c,path,dict(archive,revision=read(c,path)["revision"]))
    post(c,path,dict(goal(read(c,path)["revision"],goal_id=b["key"]),status="paused"))
    transfer(c,path,"5","savings")
    transfer(c,path,"2","savings","withdraw")
    transfer(c,path,"9","emergency")
    transfer(c,path,"2","emergency","withdraw")
    post(c,path,cmd("resume",read(c,path)["revision"]))
    m = post(c,path,advance(read(c,path)))["month"]
    assert m["funds"]["unallocated"] == "5.00"
    assert m["funds"]["emergency"]["balance"] == "8.00"
    assert m["scheduled_savings"] == "3.00" and m["withdrawals"] == "104.00"
    assert m["manual_savings"] == "114.00"
    assert m["funds"]["goals"][0]["status"] == "archived"


def test_essential_shortfall(app):
    c,path,*_ = session(app,days=60,savings="20",income="0")
    post(c,path,reserve(0))
    start(c,path,1)
    transfer(c,path,"10","emergency")
    m = post(c,path,advance(read(c,path)))["month"]
    assert m["outstanding"] == "24990.00" and not m["movements"]
    transfer(c,path,"10","emergency","withdraw")
    assert c.post(path,json=move(read(c,path),"1","savings")).status_code == 409


def test_retries_rollback_drift_and_owner(app, monkeypatch):
    c,path,*_ = session(app)
    post(c,path,reserve(0))
    current = start(c,path,1)
    body = move(current,"10","savings")
    other = browser(app)
    login(other)
    assert other.post(path,json=body).status_code == other.get(path+"/savings").status_code == 404
    assert c.post(path,json=dict(body,confirmed=False)).status_code == 409
    assert c.post(path,json=dict(body,amount="100001")).status_code == 409
    with monkeypatch.context() as patch:
        def fail(*args):
            raise RuntimeError("after transfer")
        patch.setattr(repo,"append",fail)
        for request in (body,advance(current)):
            with pytest.raises(RuntimeError):
                post(c,path,request)
    assert read(c,path) == current
    with ThreadPoolExecutor(3) as pool:
        assert len({r["revision"] for r in pool.map(lambda _:post(c,path,body),range(3))}) == 1
        now = read(c,path)
        assert sorted(pool.map(lambda _:c.post(path,json=move(now,"2","savings")).status_code,range(2))) == [200,409]
    assert c.post(path,json=dict(body,amount="20")).status_code == 409
    assert read(c,path)["checkpoint"]["funds"]["unallocated"] == "12.00"
    with app.state.engine.begin() as db:
        db.execute(text("UPDATE ledger_balances SET balance=balance+1 WHERE book_id=:id AND account='savings'"),
                   dict(id=current["book_id"]))
    assert c.get(path).status_code == 409


def test_integrated_three_year_cost(app):
    from time import perf_counter

    c,path,*_ = session(app, days=1096, debt="0")
    post(c,path,allocate(0,"Basics","25000","essential"))
    post(c,path,reserve(1,monthly="500",general="300",target="30000"))
    post(c,path,goal(2,target="90000",monthly="2000"))
    detail = start(c,path,3)
    cursor = detail["checkpoint"]["ledger_cursor"]
    then = perf_counter()
    for period in range(1,37):
        receipt = post(c,path,cmd("advance",period+4,ledger_cursor=cursor))
        cursor = receipt["ledger_cursor"]
        if period in (12,36):
            print(f"Integrated {period} periods {perf_counter()-then:.3f}s")
    assert read(c,path)["state"] == "completed"
    assert receipt["month"]["funds"]["savings"] == "82800.00"
    assert receipt["month"]["funds"]["emergency"]["balance"] == "18000.00"
    assert len(read(c,path+"/savings?offset=100&limit=20")) == 8


def test_old_bill_mapping_and_budget_freeze(app):
    from test_cashflow import config

    c,path,*_ = session(app, days=60, savings="0",income="100",essential="0",discretionary="0")
    bill = config(allocation="additional", amount="130",end=1)
    post(c,path,bill)
    post(c,path,allocate(1,"One bill","100",bill["key"]))
    post(c,path,reserve(2))
    first = post(c,path,advance(start(c,path,3)))["month"]
    assert first["budget"]["current_paid"] == "100.00" and first["outstanding"] == "30.00"
    second = post(c,path,advance(read(c,path)))["month"]
    assert second["budget"]["settled_arrears"] == "30.00"
    assert second["budget"]["current_paid"] == "0.00"
    assert second["scheduled_savings"] == "70.00"
    assert read(c,path+"/months")[1]["month"] == first


def test_profile_plan_has_no_cash_effect(app):
    from test_profiles import change, root
    from test_simulations import base, opening

    c,path,*_ = session(app)
    profile = root+"/"+read(c,path)["profile_id"]
    plan = dict(allocations=[dict(category="Home",kind="Transfer",amount="200")],
                goals=[dict(name="Travel",saved="90000",target="100000",deadline="2032-04")])
    post(c,profile,change("plan",plan=plan))
    new = post(c,base,dict(opening(profile),profile_version=2))
    snapshot = read(c,base+"/"+new["id"])["checkpoint"]
    assert snapshot["budget"]["transfers"] == "200.00"
    assert snapshot["funds"]["savings"] == "0.00" and not snapshot["funds"]["goals"]
    assert "Travel" in snapshot["suggestions"]
    assert read(c,path)["checkpoint"]["budget"]["transfers"] == "0.00"
