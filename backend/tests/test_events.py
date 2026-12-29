from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
from time import perf_counter

import pytest
from numpy.random import PCG64

from app.repositories import simulations as repo
from app.services import simulations
from test_cashflow import session, start, post, advance
from test_identity import app, browser, login
from test_debt import loan, step
from test_savings import goal, reserve, transfer, move
from test_simulations import base, opening, read, cmd


def seed(index):
    for n in range(10000):
        rng=PCG64(n)
        if int(rng.random_raw())*20 >> 64 == index and int(rng.random_raw())*20 >> 64 < 12:
            return f"{n:032x}"
    raise AssertionError()


def dynamic(app, monkeypatch, index, **values):
    args=dict(days=60, savings="95000", income="0", debt="0", essential="0", discretionary="0")
    c,other,token,user=session(app,**{**args,**values})
    body=dict(opening(read(c,other)["profile_id"]),action="create_events",start_date="2028-01-01")
    with monkeypatch.context() as patch:
        patch.setattr(simulations,"token_hex",lambda _:seed(index))
        path=base+"/"+post(c,base,body)["id"]
    assert post(c,base,body)["id"]==path.split("/")[-1]
    return c,path,user


def trigger(c,path):
    before=read(c,path)
    url=path+f"/preview?revision={before['revision']}"
    preview=read(c,url)
    assert read(c,url)==preview and read(c,path)==before
    body=advance(before)
    receipt=post(c,path,body)
    assert receipt==post(c,path,body)
    assert receipt["pending"]==preview
    after=read(c,path)
    assert after["state"]=="decision_required" and after["current_date"]==before["current_date"]
    assert after["checkpoint"]["period"]==before["checkpoint"]["period"]
    assert c.post(path,json=advance(after)).status_code==409
    assert c.post(path,json=move(after,"1","savings")).status_code==409
    assert c.post(path,json=cmd("pause",after["revision"])).status_code==409
    return after


def resolve(pending,choice):
    cp=pending["checkpoint"]
    return cmd("resolve_event",pending["revision"],choice=choice,confirmed=True,
               decision_id=cp["pending_decision"]["id"],ledger_cursor=cp["ledger_cursor"])


def test_reserve_crisis(app,monkeypatch):
    c,path,_=dynamic(app,monkeypatch,12)
    post(c,path,reserve(0,monthly="0"))
    start(c,path,1)
    transfer(c,path,"50000","emergency")
    pending=trigger(c,path)
    result=post(c,path,resolve(pending,"emergency"))["month"]
    assert result["closing"]=="45000.00" and result["funds"]["emergency"]["balance"]=="15000.00"
    assert result["recovery"][0]["status"]=="Acute event resolved"
    assert result["recovery"][0]["reserve_gap"]=="35000.00"
    transfer(c,path,"35000","emergency")
    assert step(c,path)["recovery"][0]["status"]=="Recovered"


def test_partial_payment(app,monkeypatch):
    c,path,_=dynamic(app,monkeypatch,13,savings="0",income="8000")
    start(c,path)
    pending=trigger(c,path)
    result=post(c,path,resolve(pending,"bank"))["month"]
    assert result["outstanding"]=="12000.00" and result["closing"]=="0.00"
    assert result["financing"]=="0.00"
    last=step(c,path)
    assert last["recovery"][0]["remaining"]=="4000.00" and last["outstanding"]=="4000.00"
    assert len(last["recovery"][0]["payments"])==2


def test_restart_race_rollback(app,monkeypatch):
    c,path,user=dynamic(app,monkeypatch,14,income="5000",essential="500",discretionary="100")
    start(c,path)
    loan(c,path,principal="12000",automatic=True)
    pending=trigger(c,path)
    assert read(c,path+"/months")==[]
    second=browser(app)
    login(second,user)
    assert read(second,path)==pending
    body=resolve(pending,"loan")
    for invalid in (dict(body,revision=0),dict(body,ledger_cursor=0),dict(body,choice="emergency")):
        assert c.post(path,json=invalid).status_code==409
    invalid=dict(body,decision_id=str(uuid4()))
    assert c.post(path,json=invalid).status_code==409
    other=browser(app)
    login(other)
    assert other.post(path,json=body).status_code==404
    with monkeypatch.context() as patch:
        def fail(*args):
            raise RuntimeError("interrupted")
        patch.setattr(repo,"append",fail)
        with pytest.raises(RuntimeError):
            post(c,path,body)
    assert read(c,path)==pending
    with ThreadPoolExecutor(3) as pool:
        receipts=list(pool.map(lambda _:post(second,path,body),range(3)))
    assert all(r==receipts[0] for r in receipts)
    assert c.post(path,json=dict(body,choice="defer")).status_code==409
    month=receipts[0]["month"]
    assert month["accrued"]=="120.00" and month["income"]=="5000.00"
    assert month["paid"]=="15600.00" and month["event_financing"]=="15000.00"
    assert month["recovery"][0]["status"]=="Associated debt outstanding"
    assert receipts[0]["ledger_cursor"]==pending["checkpoint"]["ledger_cursor"]+2
    assert read(c,path+"/months")==receipts[:1]
    assert step(c,path)["recovery"][0]["repaid"]!="0.00"


@pytest.mark.parametrize("choice",["general","goal","defer"])
def test_explicit_sources(app,monkeypatch,choice):
    c,path,_=dynamic(app,monkeypatch,15)
    g=goal(0,monthly="0")
    post(c,path,g)
    start(c,path,1)
    transfer(c,path,"8000","savings")
    transfer(c,path,"8000",goal_id=g["key"])
    pending=trigger(c,path)
    option=choice if choice!="goal" else "goal_"+g["key"].replace("-","")
    result=post(c,path,resolve(pending,option))["month"]
    assert result["funds"]["savings"]==("16000.00" if choice=="defer" else "8000.00")
    assert result["outstanding"]==("8000.00" if choice=="defer" else "0.00")


@pytest.mark.parametrize("index",[18,19])
def test_automatic_events(app,monkeypatch,index):
    c,path,_=dynamic(app,monkeypatch,index,income="1000")
    start(c,path)
    result=step(c,path)
    if index==19:
        assert result["refund"]=="3000.00" and result["closing"]=="99000.00"
    else:
        assert result["event"]["code"]=="interruption"
        assert step(c,path)["income"]=="750.00"


@pytest.mark.parametrize("days,income", [(31,"2000"),(60,"0")])
def test_ineligible_interruption_still_consumes_draw(app,monkeypatch,days,income):
    c,path,_=dynamic(app,monkeypatch,18,days=days,income=income)
    initial=start(c,path)
    event=step(c,path)["event"]
    assert event["code"]=="none"
    assert event["next_state"]!=initial["checkpoint"]["random_state"]


def test_no_savings_before_or_during_unpaid_crisis(app,monkeypatch):
    c,path,_=dynamic(app,monkeypatch,16,income="10000",savings="0")
    post(c,path,reserve(0))
    start(c,path,1)
    pending=trigger(c,path)
    assert "funds" not in pending["checkpoint"]["pending"]
    result=post(c,path,resolve(pending,"defer"))["month"]
    assert result["scheduled_savings"]=="0.00" and result["outstanding"]=="12000.00"
    assert result["closing"]=="10000.00"
    later=step(c,path)
    assert later["outstanding"]=="0.00" and later["recovery"][0]["status"]=="Recovery in progress"


def test_three_year_decisions(app,monkeypatch):
    c,path,_=dynamic(app,monkeypatch,12,days=1096,income="50000",essential="12000")
    post(c,path,reserve(0))
    initial=start(c,path,1)
    loan(c,path,automatic=True)
    before=read(c,path)
    then=perf_counter()
    count=0
    for period in range(1,37):
        result=post(c,path,advance(before))
        if "pending" in result:
            count+=1
            result=post(c,path,resolve(read(c,path),"bank"))
        assert result["month"]["period"]==period
        before=read(c,path)
        if period in (12,36):
            print(f"Event timeline {period} months, {count} decisions {perf_counter()-then:.3f}s")
    assert before["state"]=="completed"
    assert read(c,path+"?through=3")==initial
