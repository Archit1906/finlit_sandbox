from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal as D

import pytest

from app.engines import health, insights
from test_cashflow import advance, config, post, session, start
from test_debt import loan, command, running, step
from test_events import dynamic, trigger, resolve
from test_identity import app, browser, login
from test_savings import reserve, transfer, goal
from test_simulations import read, saved


def test_weighted():
    result=health.summarize([D(".8"),D(".7"),D(".85"),None,D(".6"),None])
    assert (result["score"],result["earned"],result["coverage"])==("76.00","57.00",75)
    empty=health.summarize([None]*6)
    assert empty["score"] is None and not empty["coverage"] and not empty["classification"]
    with pytest.raises(ValueError):
        health.summarize([D("1.001")]*6)
    assert health.VERSION!=insights.VERSION and insights.VERSION=="health-v1"


@pytest.mark.parametrize("ratio,score,label",[(".80005","80.00","Strong"),(".59995","60.00","Stable"),
                                              (".40","40.00","Vulnerable"),(".3999","39.99","Critical")])
def test_rounding(ratio,score,label):
    r=health.summarize([D(ratio)]+[None]*5)
    assert (r["score"],r["classification"],r["limited"])==(score,label,True)


def test_pending_and_recovery(app,monkeypatch):
    c,path,_=dynamic(app,monkeypatch,12)
    post(c,path,reserve(0,monthly="0"))
    start(c,path,1)
    transfer(c,path,"50000","emergency")
    pending=trigger(c,path)
    url=path+"/health"
    assert read(c,url)["items"]==[]
    body=resolve(pending,"emergency")
    assert post(c,path,body)==post(c,path,body)
    with ThreadPoolExecutor(2) as pool:
        a,b=list(pool.map(lambda _:read(c,url),range(2)))
    assert a==b and len(a["items"])==1
    first=a["latest"]
    assert first["components"][4]["points"]=="5.00"
    transfer(c,path,"35000","emergency")
    step(c,path)
    latest=read(c,url+"?limit=1")
    assert latest["latest"]["components"][4]["points"]=="10.00"
    assert latest["more"] and read(c,url+"?before=2")["items"]==[first]
    assert read(c,path+"?through="+str(first["revision"]))["digest"]==first["digest"]
    other=browser(app)
    login(other)
    assert other.get(url).status_code==404
    assert c.get(url+"?revision=0").status_code==409


def test_catchup(app):
    c,path=running(app,savings="0",debt="2000",income="500")
    key=loan(c,path,principal="2000",tenure=2,annual="0",funding="opening")
    step(c,path)
    first=read(c,path+"/health")["latest"]
    assert first["score"]=="0.00" and first["coverage"]==20
    post(c,path,command(c,path,"repay",contract=key,amount="500",mode="partial"))
    step(c,path)
    second=read(c,path+"/health")["latest"]
    assert second["components"][1]["points"]=="2.50"
    assert "500.00 of ₹2000.00" in second["components"][1]["basis"]


def test_savings_caps_and_essentials(app):
    c,path,*_=session(app,days=1,essential="310",income="3100",discretionary="0",debt="0",savings="40")
    post(c,path,config(amount="100"))
    post(c,path,config(1,amount="310",allocation="additional"))
    post(c,path,reserve(2,monthly="3100",target="10"))
    post(c,path,goal(3,monthly="3100",target="100"))
    start(c,path,4)
    transfer(c,path,"5","emergency")
    step(c,path)
    first=read(c,path+"/health")["latest"]
    liquidity,_,savings=first["components"][:3]
    assert liquidity["inputs"]["full_month_essentials"]=="620.00"
    assert savings["inputs"]["requested"]=="105.00"
    assert "620.00" in liquidity["basis"]
    assert "₹80.00 of ₹105.00" in savings["basis"] and savings["points"]=="15.24"
    assert first["coverage"]==65 and len(first["missing"])==3


def test_essential_shortfall(app):
    c,path,*_=session(app,savings="0",income="0",essential="10",debt="0")
    post(c,path,reserve(0))
    start(c,path,1)
    step(c,path)
    result=read(c,path+"/health")["latest"]
    assert result["components"][1]["points"]=="20.00"
    assert "blocked" in result["components"][2]["basis"] and result["warnings"]


@pytest.mark.parametrize("saved",["legacy","clock","cashflow"],indirect=True)
def test_prior_engine(saved):
    c,path,*_=saved
    data=read(c,path)
    if data["checkpoint"]["versions"]["engine"]=="life-session-v3":
        start(c,path)
        step(c,path)
        assert read(c,path+"/health")["latest"]["coverage"]==45
    else:
        assert read(c,path+"/health")["latest"] is None


def test_corrupt_evidence_rejected(app,monkeypatch):
    from app.repositories import simulations as repo
    from sqlalchemy import text
    c,path=running(app)
    step(c,path)
    before=read(c,path)
    original=repo.history
    def altered(*args):
        rows=original(*args)
        rows[-1]["snapshot"]["month"]["income"]="123.45"
        return rows
    with monkeypatch.context() as patch:
        patch.setattr(repo,"history",altered)
        for suffix in ("/health","/timeline?offset=1000"):
            assert c.get(path+suffix).status_code==409
    with app.state.engine.begin() as db:
        db.execute(text("UPDATE ledger_balances SET balance=balance+1 WHERE book_id=:id AND account='available'"),
                   dict(id=before["book_id"]))
    for suffix in ("/health","/timeline"):
        assert c.get(path+suffix).status_code==409


@pytest.mark.parametrize("index,expected",[(13,"2.00"),(18,"0.00"),(19,None)])
def test_crisis_sources(app,monkeypatch,index,expected):
    c,path,_=dynamic(app,monkeypatch,index,savings="0",income="8000")
    start(c,path)
    if index==13:
        post(c,path,resolve(trigger(c,path),"bank"))
    else:
        step(c,path)
    first=read(c,path+"/health")["latest"]
    assert first["components"][4]["points"]==expected
    if index==13:
        step(c,path)
        assert read(c,path+"/health")["latest"]["components"][4]["points"]=="4.00"
        assert any("earlier obligation" in r["title"] for r in read(c,path+"/timeline?period=2")["items"])


def test_coverage_change(app):
    c,path=running(app,essential="500",income="1200")
    step(c,path)
    post(c,path,reserve(read(c,path)["revision"],monthly="1000",target="700"))
    step(c,path)
    second=read(c,path+"/health")["latest"]
    assert second["components"][2]["points"]=="19.95"
    assert second["coverage"]==65 and "basis changed" in second["changes"][0]



@pytest.mark.parametrize("engine_name",["BUDGET","SAVINGS"])
def test_older_planning_versions(app,monkeypatch,engine_name):
    from app.engines import simulations
    with monkeypatch.context() as patch:
        patch.setattr(simulations,"VERSIONS",getattr(simulations,engine_name))
        c,path,*_=session(app)
    start(c,path)
    step(c,path)
    result=read(c,path+"/health")["latest"]
    assert result["coverage"]==45 and result["limited"]
    assert result["components"][2]["points"] is None


def test_private_context_and_bounds(app):
    c,path=running(app)
    other=browser(app)
    for route in ("/health","/timeline"):
        assert other.get(path+route).status_code==401
        assert c.get(path+route,headers={"x-finlit-context":"unrelated"}).status_code==409
        assert c.get(path+route+"?limit=61").status_code==422
