from concurrent.futures import ThreadPoolExecutor

import pytest

from test_cashflow import start, post, advance
from test_debt import running, loan, command
from test_events import dynamic, trigger, resolve
from test_identity import app, browser, login
from test_savings import reserve, transfer
from test_simulations import read, saved


def test_history(app, monkeypatch):
    c,path,_ = dynamic(app, monkeypatch, 12)
    post(c,path,reserve(0,monthly="0"))
    start(c,path,1)
    transfer(c,path,"50000","emergency")
    pending = trigger(c,path)
    url = path+"/timeline"
    frozen = read(c,url+"?category=decision")["items"][0]
    assert frozen["status"]=="pending" and not frozen["comparison"]
    post(c,path,resolve(pending,"emergency"))
    final = read(c,path)
    with ThreadPoolExecutor(2) as pool:
        a,b = list(pool.map(lambda _:read(c,url),range(2)))
    assert a==b and read(c,path)==final
    rows = a["items"]
    assert len({r["id"] for r in rows})==a["total"]
    order = [(r["date"],r["revision"],r["sequence"]) for r in rows]
    assert order==sorted(order)
    assert rows==read(c,url+"?limit=3")["items"]+read(c,url+"?offset=3")["items"]
    first,last = read(c,url+"?period=1&category=decision")["items"]
    assert first==frozen and last["options"]==first["options"] and last["choice"]=="emergency"
    assert read(c,url+"?entry="+last["id"])["items"]==[last]
    assert len(last["transactions"])==2
    assert any("Emergency decreased" in fact for fact in last["evaluation"]["facts"])
    assert any("recovery" in tip for tip in last["evaluation"]["lessons"])
    impact = {r["name"]:r for r in last["comparison"]}
    assert impact["Available bank"]["after"]=="45000.00"
    assert impact["Emergency"]["after"]=="15000.00" and impact["Net worth"]["change"]=="-35000.00"
    other=browser(app)
    login(other)
    assert other.get(url).status_code==404
    assert c.get(url+"?revision=0").status_code==409
    assert c.get(url+"?category=unknown").status_code==422


def test_immediate_only(app,monkeypatch):
    c,path,_=dynamic(app,monkeypatch,15,income="20000")
    post(c,path,reserve(0))
    start(c,path,1)
    row=post(c,path,resolve(trigger(c,path),"bank"))["month"]
    assert row["scheduled_savings"]=="5000.00"
    decision=read(c,path+"/timeline?category=decision")["items"][-1]
    assert len(decision["transactions"])==1
    assert decision["comparison"][0]["change"]=="-8000.00"


def test_contracts(app):
    c,path=running(app)
    loan(c,path,principal="20000")
    impact=read(c,path+"/timeline?category=debt")["items"][0]["comparison"]
    changes={r["name"]:r["change"] for r in impact}
    assert changes["Available bank"]==changes["Loan principal"]=="20000.00"
    assert changes["Net worth"]=="0.00"
    card=command(c,path,"card",name="Practice",limit="10000",annual="12",automatic=False)
    post(c,path,card)
    post(c,path,command(c,path,"purchase",contract=card["key"],amount="1200",description="Books"))
    post(c,path,advance(read(c,path)))
    assert any("shortfall" in r["title"] for r in read(c,path+"/timeline")["items"])


@pytest.mark.parametrize("saved",["legacy","clock","cashflow"],indirect=True)
def test_legacy(saved):
    c,path,*_=saved
    assert read(c,path+"/timeline")["items"][0]["category"]=="session"
