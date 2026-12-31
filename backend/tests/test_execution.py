from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4
import pytest
from test_identity import app,browser,login
from test_cashflow import session,start,read,advance
from test_simulations import base,opening,cmd


def enabled(app,events=False,days=130):
    c,path,token,user=session(app,days=days,debt="0")
    body=dict(opening(read(c,path)["profile_id"]),start_date="2028-01-31",
              action="create_invest_events" if events else "create_invest")
    result=c.post(base,json=body)
    result.raise_for_status()
    path=base+"/"+result.json()["id"]
    start(c,path)
    return c,path


def preview(c,path,operation,ok=True,**fields):
    s=read(c,path)
    body=dict(action="invest",operation=operation,revision=s["revision"],key=str(uuid4()),
              ledger_cursor=s["checkpoint"]["ledger_cursor"],**fields)
    result=c.post(path+"/investment-preview",json=body)
    if not ok:
        assert result.status_code in (409,422)
        return
    result.raise_for_status()
    assert read(c,path)==s
    return dict(body,proof=result.json()["proof"],confirmed=True)


def book(c,path):
    return read(c,path+"/portfolio?revision="+str(read(c,path)["revision"]))


def execute(c,path,operation,**fields):
    body=preview(c,path,operation,**fields)
    r=c.post(path,json=body)
    r.raise_for_status()
    assert c.post(path,json=body).json()==r.json()
    return book(c,path)


def test_execution(app,monkeypatch):
    c,path=enabled(app)
    assert book(c,path)["status"]=="uninitialized"
    execute(c,path,"activate")
    preview(c,path,"fund",False,amount="100001")
    assert execute(c,path,"fund",amount="2000")["investment_cash"]=="2000.00"
    for key,q in (("edu-001","1.1"),("edu-002","0.0011"),("edu-004","1")):
        preview(c,path,"buy",False,instrument=key,quantity=q)
    preview(c,path,"buy",False,instrument="edu-002",amount="499")
    stock=dict(instrument="edu-001",quantity="2")
    one,two=[preview(c,path,"buy",**stock) for _ in range(2)]
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(lambda b:c.post(path,json=b).status_code,[one,two]))==[200,409]
    assert c.post(path,json=dict(one,quantity="1")).status_code==409
    assert book(c,path)["positions"][0]["quantity"]=="2"
    preview(c,path,"withdraw",False,amount="1000")
    assert execute(c,path,"redeem",**dict(stock,quantity="1"))["positions"][0]["quantity"]=="1"
    assert not execute(c,path,"redeem",**dict(stock,quantity="1"))["positions"]
    assert execute(c,path,"withdraw",amount="500")["investment_cash"]=="1500.00"
    body=preview(c,path,"buy",instrument="edu-002",amount="500")
    assert c.post(path,json=dict(body,proof="0"*64)).status_code==409
    other=browser(app)
    login(other)
    assert other.post(path,json=body).status_code==404
    from app.repositories import investments
    before=read(c,path)
    with monkeypatch.context() as m:
        def fail(*args):
            raise ValueError("rollback")
        m.setattr(investments,"append",fail)
        assert c.post(path,json=body).status_code==409
    assert read(c,path)==before
    c.post(path,json=body).raise_for_status()
    before=book(c,path)
    c.post(path,json=advance(read(c,path))).raise_for_status()
    assert book(c,path)["positions"]==before["positions"]
    assert read(c,path+"/overview")["overview"]["health"]["latest"]
    assert read(c,path+"/timeline")["items"]


def test_boundaries(app):
    c,path=enabled(app,True)
    execute(c,path,"activate")
    execute(c,path,"fund",amount="5000")
    c.post(path,json=cmd("pause",4)).raise_for_status()
    execute(c,path,"buy",instrument="edu-006",quantity="0.001")
    c.post(path,json=cmd("resume",6)).raise_for_status()
    c.post(path,json=advance(read(c,path))).raise_for_status()
    assert book(c,path)["positions"]
    if read(c,path)["state"]=="decision_required":
        preview(c,path,"withdraw",False,amount="1")
    c,path,*_=session(app)
    start(c,path)
    preview(c,path,"activate",False)


def test_missing_and_lifecycle(app,monkeypatch):
    from app.engines import execution
    c,path=enabled(app,days=3)
    execute(c,path,"activate")
    execute(c,path,"fund",amount="2000")
    preview(c,path,"buy",False,instrument="edu-003",quantity="1000")
    with monkeypatch.context() as m:
        m.setattr(execution,"reference",lambda *args:None)
        preview(c,path,"buy",False,instrument="edu-003",quantity="1")
    b=preview(c,path,"buy",instrument="edu-003",amount="500")
    assert c.post(path,json=dict(b,price="1")).status_code==422
    result=c.post(path,json=b)
    result.raise_for_status()
    c.post(path,json=advance(read(c,path))).raise_for_status()
    assert c.post(path,json=b).json()==result.json()
    assert not book(c,path)["execution"]
    preview(c,path,"withdraw",False,amount="1")
