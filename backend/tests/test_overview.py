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


@pytest.mark.parametrize("events", [True, False])
@pytest.mark.parametrize("funded", [True, False])
def test_complete_journey(app,monkeypatch,events,funded):
    from decimal import Decimal
    from test_cashflow import config
    from test_budgets import allocate
    from app.services.simulations import Timeline
    from app.services.access import Credentials, authorized
    from fastapi import Request, Response
    from uuid import UUID

    params=dict(days=60,savings="100000" if funded else "0",income="50000" if funded else "100",
                essential="20000",discretionary="5000",debt="0")
    if events:
        c,path,user=dynamic(app,monkeypatch,12,**params)
    else:
        c,path,_,user=session(app,**params)
    post(c,path,config(0,amount="5000"))
    post(c,path,allocate(1,"Living","20000","essential"))
    post(c,path,reserve(2))
    post(c,path,goal(3))
    start(c,path,4)
    loan(c,path,principal="10000",tenure=2,automatic=True)
    card=command(c,path,"card",name="Practice",annual="12",automatic=True,limit="5000")
    post(c,path,card)
    post(c,path,command(c,path,"purchase",contract=card["key"],description="Books",amount="1000"))
    before=read(c,path)
    body=advance(before)
    wrong=dict(body,ledger_cursor=0)
    assert c.post(path,json=wrong).status_code==409
    preview=read(c,path+f"/preview?revision={before['revision']}")
    assert read(c,path)==before
    with ThreadPoolExecutor(2) as pool:
        a,b=list(pool.map(lambda _:post(c,path,body),range(2)))
    assert a==b
    if events:
        assert a["pending"]==preview
        pending=read(c,path)
        choice=resolve(pending,"bank" if funded else "defer")
        c=browser(app)
        login(c,user)
        assert read(c,path)==pending
        with ThreadPoolExecutor(2) as pool:
            a,b=list(pool.map(lambda _:post(c,path,choice),range(2)))
        assert a==b
    first=a["month"]
    assert first["recurring"]=="5000.00"
    assert first["interest_paid"]==("100.00" if funded else "0.00")
    assert Decimal(first["outstanding"])>0 if not funded else first["outstanding"]=="0.00"
    assert dashboard(c,path)["health"]["latest"]["period"]==1
    saved=post(c,path,cmd("pause",a["revision"]))
    c=browser(app)
    login(c,user)
    post(c,path,cmd("resume",saved["revision"]))
    last=step(c,path)
    d=dashboard(c,path)
    assert d["final"]["Credit purchases"]=="1000.00"
    assert d["final"]["Financing inflows"]=="10000.00"
    assert d["balances"]["Net worth"]==last["funds"]["net_worth"]
    assert len(d["health"]["items"])==2
    if funded:
        assert d["balances"]["Loan principal"]=="0.00"
        assert last["scheduled_savings"]=="12000.00"
        assert last["debt"]["accounts"][1]["carried"]=="5.00"
        assert d["final"]["Final debt"]=="5.00"
        assert d["final"]["Principal repaid"]=="10995.00"
        assert last["debt"]["accounts"][1]["interest"]=="0.00"
        if events:
            assert last["recovery"][0]["status"]=="Recovered"
    else:
        assert last["scheduled_savings"]=="0.00" and Decimal(last["outstanding"])>0
        assert Decimal(d["balances"]["Card principal"])==1000
    assert read(c,path+"/timeline?category=session")["items"][-1]["title"]=="Simulation completed"
    receipts=read(c,path+"/months")
    assert len(receipts)==2 and receipts[1]==a and receipts[0]["month"]==last

    @app.get("/inspect-book")
    def inspect_book(request: Request,response: Response):
        with authorized(request) as (db,actor):
            service=Timeline(db,actor,Credentials(request,response))
            header=service.header(UUID(path.split("/")[-1]))
            rows,batch=[],{}
            service.verified(header,batch=batch,verified_rows=rows)
            for entry in batch["state"].entries:
                assert sum(entry.legs.values())==0
            for row in rows:
                assert all(Decimal(line["amount"])>=0 for line in row["snapshot"]["balances"]
                           if line["account"] in ("held","available","emergency","savings"))
            return len(batch["state"].entries)
    assert read(c,"/inspect-book")==d["cursor"]
