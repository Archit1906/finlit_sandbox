from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.engines.debt import projection
from test_identity import app, browser, login
from test_cashflow import session, start, post, advance
from test_simulations import cmd, read


def running(app, **kwargs):
    params = dict(days=121, savings="50000", debt="0", essential="0", discretionary="0", income="0")
    c,path,*_ = session(app, **{**params, **kwargs})
    start(c,path)
    return c,path


def command(c,path,action,**fields):
    state = read(c,path)
    return cmd(action,state["revision"],ledger_cursor=state["checkpoint"]["ledger_cursor"],confirmed=True,**fields)


def loan(c,path,**changes):
    terms = dict(principal="100000",annual="12",tenure=12,funding="borrow",category="personal",automatic=False)
    body = command(c,path,"loan",**{**terms,**changes})
    assert post(c,path,body) == post(c,path,body)
    return body["key"]


def view(c,path):
    return read(c,path)["checkpoint"]


def step(c,path):
    return post(c,path,advance(read(c,path)))["month"]


def test_borrow_and_pay(app):
    c,path = running(app)
    key = loan(c,path)
    s = view(c,path)
    assert s["funds"]["bank"] == "150000.00" and s["debt"]["principal"]=="100000.00"
    assert s["funds"]["net_worth"] == "50000.00"
    payment = command(c,path,"repay",mode="partial",amount="10000",contract=key)
    with ThreadPoolExecutor(3) as pool:
        assert len({r["revision"] for r in pool.map(lambda _:post(c,path,payment),range(3))})==1
    assert c.post(path,json=dict(payment,amount="11")).status_code==409
    s = view(c,path)
    assert s["funds"]["bank"]=="140000.00" and s["debt"]["principal"]=="90000.00"
    assert s["funds"]["net_worth"]=="50000.00"
    other=browser(app)
    login(other)
    assert other.post(path,json=payment).status_code==404
    assert other.get(path+"/emi?principal=1&annual=0&tenure=1").status_code==404
    post(c,path,command(c,path,"repay",mode="full",contract=key))
    assert view(c,path)["debt"]["accounts"][0]["status"]=="closed"


def test_interest_and_assignment(app):
    c,path=running(app,debt="120000")
    key=loan(c,path,principal="120000",funding="opening")
    assert view(c,path)["funds"]["bank"]=="50000.00"
    assert view(c,path)["debt"]["unassigned"]=="0.00"
    m=step(c,path)
    assert m["accrued"]=="1200.00" and m["debt"]["liabilities"]=="121200.00"
    post(c,path,command(c,path,"repay",mode="partial",amount="1200",contract=key))
    s=view(c,path)
    assert s["funds"]["net_worth"]==m["funds"]["net_worth"]=="-71200.00"
    assert s["debt"]["interest"]=="0.00"
    assert step(c,path)["accrued"]=="1200.00"


def test_emi_precision():
    schedule=projection("100000","12",12)
    assert schedule["emi"]=="8884.88"
    assert schedule["schedule"][-1]["balance"]=="0.00"
    assert sum(Decimal(row["principal"]) for row in schedule["schedule"])==100000
    assert projection("100","0",3)["schedule"][-1]["payment"]=="33.34"


def test_partial_and_missed_dues(app):
    c,path=running(app,days=61,savings="0",debt="31000",income="5",discretionary="10")
    loan(c,path,principal="31000",tenure=3,automatic=True,funding="opening")
    first=step(c,path)
    assert first["interest_paid"]=="5.00" and first["paid"]=="0.00"
    second=step(c,path)
    assert second["accrued"]=="310.00" and second["debt"]["streak"]==2
    last=step(c,path)
    assert last["accrued"]=="10.00"
    assert last["debt"]["accounts"][0]["remaining"]==1
    assert last["debt"]["activity"][0]["new_due"]=="0.00"


def test_card(app):
    c,path=running(app)
    card=command(c,path,"card",name="Practice",limit="10000",annual="12",automatic=False)
    post(c,path,card)
    key=card["key"]
    post(c,path,command(c,path,"purchase",amount="10000",description="Laptop",contract=key))
    s=view(c,path)
    assert s["funds"]["bank"]=="50000.00" and s["funds"]["net_worth"]=="40000.00"
    assert s["debt"]["principal"]=="10000.00"
    assert any(r["account"]=="credit_expense" and r["amount"]=="10000.00" for r in s["balances"])
    m=step(c,path)
    assert m["accrued"]=="0.00" and m["debt"]["dues"]=="500.00"
    m=step(c,path)
    assert m["accrued"]=="100.00" and m["debt"]["accounts"][0]["available"]=="0.00"
    assert any("exceeds limit" in w for w in m["debt"]["warnings"])
    assert c.post(path,json=command(c,path,"purchase",amount="1",description="X",contract=key)).status_code==409
    post(c,path,command(c,path,"repay",mode="minimum",contract=key))
    assert view(c,path)["debt"]["dues"]=="0.00"
    post(c,path,command(c,path,"repay",mode="full",contract=key))
    post(c,path,command(c,path,"close_card",contract=key))
    assert view(c,path)["debt"]["accounts"][0]["status"]=="closed"
