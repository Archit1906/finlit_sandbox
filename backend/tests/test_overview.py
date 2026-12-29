from concurrent.futures import ThreadPoolExecutor

import pytest
from test_identity import app, browser, login
from test_cashflow import advance, post, session, start
from test_debt import command, loan, step
from test_savings import goal, reserve
from test_events import dynamic, trigger, resolve
from test_simulations import cmd, read, saved


def dashboard(c, path):
    d=read(c,path+"/overview")
    s=read(c,path)
    assert d["checkpoint"]==s["checkpoint"] and d["digest"]==s["digest"]
    o=d["overview"]
    assert (o["simulation"],o["revision"],o["cursor"])==(s["id"],s["revision"],s["checkpoint"]["ledger_cursor"])
    return o


def test_controlled(app):
    c,path,*_=session(app,days=60,debt="0")
    post(c,path,reserve(0))
    post(c,path,goal(1))
    initial=start(c,path,2)
    assert "advance" in dashboard(c,path)["capabilities"]
    first=step(c,path)
    o=dashboard(c,path)
    v=o["balances"]
    assert first["net"]=="15000.00"
    assert (v["Available bank"],v["Emergency"],v["Goal allocations"])==("103000.00","5000.00","7000.00")
    assert v["Settled cash"]==v["Net worth"]=="115000.00"
    key=loan(c,path,principal="20000")
    borrowed=dashboard(c,path)
    v=borrowed["balances"]
    assert v["Available bank"]=="123000.00" and v["Loan principal"]=="20000.00" and v["Net worth"]=="115000.00"
    post(c,path,command(c,path,"repay",contract=key,mode="partial",amount="5000"))
    current=dashboard(c,path)
    v=current["balances"]
    assert v["Available bank"]=="118000.00" and v["Loan principal"]=="15000.00" and v["Net worth"]=="115000.00"
    assert current["activity"]=={"borrowing":"20000.00","principal repayment":"5000.00"}
    assert current["health"]==o["health"]
    for route in ("months","statements","savings","transactions","emi?principal=100&annual=0&tenure=1"):
        assert c.get(path+"/"+route+("&" if "?" in route else "?")+"revision=4").status_code==409
    assert read(c,path+"/statements?revision=7")[0]["month"]["closing"]=="103000.00"
    j=read(c,path+"/transactions?revision=7&limit=1")
    assert j["more"] and j["items"][0]["kind"]=="principal_repayment"
    step(c,path)
    done=dashboard(c,path)
    assert done["final"]["Financing inflows"]=="20000.00" and done["final"]["Interest accrued"]=="150.00"
    assert done["capabilities"]==["archive"]
    post(c,path,cmd("archive",done["revision"]))
    assert dashboard(c,path)["final"]==done["final"]
    assert dashboard(c,path)["capabilities"]==[]
    assert c.post(path,json=advance(read(c,path))).status_code==409


def test_pending(app,monkeypatch):
    c,path,user=dynamic(app,monkeypatch,12,savings="100")
    start(c,path)
    pending=trigger(c,path)
    assert dashboard(c,path)["capabilities"]==["resolve_event"]
    assert dashboard(c,path)["health"]["latest"] is None
    post(c,path,resolve(pending,"bank"))
    o=dashboard(c,path)
    assert o["event_paid"]=="100.00" and o["balances"]["Essential obligations"]=="34900.00"
    assert o["balances"]["Liabilities"]=="0.00"
    other=browser(app)
    login(other)
    for suffix in ("/transactions?revision=4","/statements?revision=4","/overview"):
        assert other.get(path+suffix).status_code==404
        assert c.get(path+suffix,headers={"x-finlit-context":"wrong"}).status_code==409


@pytest.mark.parametrize("saved",["legacy","clock","cashflow"],indirect=True)
def test_legacy(saved):
    c,path,*_=saved
    assert dashboard(c,path)["health"]["latest"] is None
