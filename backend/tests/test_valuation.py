from datetime import date
from decimal import Decimal as D
from types import SimpleNamespace

import pytest
from test_identity import app,browser,login
from test_cashflow import read,advance
from test_execution import enabled,execute,book
from test_investments import project,entry
from app.engines import valuation as v


def test_historical(app):
    c,path=enabled(app)
    empty=execute(c,path,"activate")["valuation"]
    assert empty["value"]=="0.00" and empty["net"]=="0.00"
    assert all(x["percent"] is None for x in empty["allocation"])
    execute(c,path,"fund",amount="10000")
    execute(c,path,"buy",instrument="edu-001",quantity="2")
    first=execute(c,path,"buy",instrument="edu-002",amount="500")["valuation"]
    assert first["net"]=="0.00" and first["deposits"]=="10000.00"
    c.post(path,json=advance(read(c,path))).raise_for_status()
    execute(c,path,"buy",instrument="edu-001",quantity="1")
    execute(c,path,"redeem",instrument="edu-001",quantity="1")
    final=execute(c,path,"withdraw",amount="500")
    val=final["valuation"]
    assert len(val["holdings"][0]["lots"])==2
    assert D(val["net"])==D(val["realized"])+D(val["unrealized"])
    assert D(val["net"])==D(val["value"])-9500
    assert sum(D(x["value"]) for x in val["allocation"])==D(val["value"])
    state=read(c,path)
    overview=read(c,path+"/overview")["overview"]["balances"]
    assert D(overview["Net worth"])==D(state["checkpoint"]["funds"]["net_worth"])+D(val["value"])
    url=path+"/performance?revision="+str(final["revision"])
    page=read(c,url+"&limit=2")
    assert page["more"] and page["items"][-1]["value"]==val["value"]
    earlier=read(c,url+"&limit=1&before="+str(first["revision"]+1))["items"][0]
    assert earlier["value"]==first["value"] and earlier["deposits"]==first["deposits"]
    assert all(x["observation"]["published"]<=earlier["cutoff"] for x in earlier["holdings"])
    assert read(c,path)==state
    other=browser(app)
    login(other)
    assert other.get(url).status_code==404
    assert c.get(path+"/performance?revision=2").status_code==409


def mark(events,day="2028-01-04"):
    return v.project(SimpleNamespace(state=project(events)),dict(revision=1,ledger_cursor=len(events),
                     current_date=day,clock={"end_exclusive":"2301-01-01"}))


def test_claims_and_incomplete(monkeypatch):
    fund=entry(1,"fund","1000")
    cash=entry(2,"hold_cash","500")
    events=[fund,cash]
    assert mark(events).value=="1000.00"
    events.append(entry(3,"acquire","500","4",cash))
    prior=mark(events)
    hold=entry(4,"hold_units",quantity="1")
    events.append(hold)
    assert mark(events).value==prior.value and D(prior.net)<0
    sale=entry(5,"dispose","300", "1",hold)
    events.append(sale)
    pending=mark(events)
    assert D(pending.net)>0 and pending.realized=="175.00"
    assert pending.allocation[-1].value=="300.00"
    events.extend([entry(6,"settle","300",related=sale),entry(7,"fee","2"),entry(8,"income","1")])
    assert D(mark(events).net)==D(pending.net)-1
    assert v.percent(D(1),D(0)) is None
    gap=mark(events,"2300-01-01")
    assert gap.value is gap.net is gap.unrealized is None and gap.subtotal=="799.00"
    assert gap.holdings[0].market_value is None
    old=v.md.Synthetic().eligible("edu-002",date(2028,1,3),v.cutoff(dict(current_date="2028-01-04",clock={"end_exclusive":"2028-02-01"})))
    monkeypatch.setattr(v.md.Synthetic,"eligible",lambda *args:old)
    assert mark(events,"2028-01-07").value is None
    from app.engines.execution import reference
    assert reference("edu-002", date(2028, 1, 7)) is None
