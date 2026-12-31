"""Explicit PostgreSQL benchmark. Run via pytest -s on a disposable cluster only."""
import os
import sys
from time import perf_counter
from datetime import date
from unittest.mock import patch

from sqlalchemy import event, text
from app.engines import installments, clock
from app.services.simulations import Timeline
from test_automatic import automatic
from test_cashflow import post, read
from test_execution import execute
from test_identity import app
from test_simulations import cmd
from test_sip import sip


def peak_mb():
    if sys.platform=="win32":
        import ctypes as ct
        counters=(ct.c_size_t*12)()
        ct.windll.psapi.GetProcessMemoryInfo(ct.c_void_p(-1), ct.byref(counters),ct.sizeof(counters))
        assert counters[1] > 0
        return round(counters[1]/1048576,1)
    import resource
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1)


def test_long_book(app):
    assert os.environ["FINLIT_BENCH_DISPOSABLE"]=="yes"
    assert clock.calendar_at(date(2028,1,31),36500).total_periods==1200
    assert clock.calendar_at(date(2028,1,31),1).total_periods==1
    days=(date(2058,1,31)-date(2028,1,31)).days
    client,path=automatic(app,days=days,savings="500000")
    execute(client,path,"activate")
    execute(client,path,"fund",amount="250000")
    result=sip(client,path,"create",start="2028-01-31",amount="500")
    revision,cursor=result["revision"],result["cursor"]
    queries=0
    @event.listens_for(app.state.engine,"before_cursor_execute")
    def count(*args):
        nonlocal queries
        queries+=1

    original, replay = installments.finish, Timeline.verified
    elapsed=accumulated=last=0
    def finish(*args):
        nonlocal last
        t=perf_counter()
        original(*args)
        last=perf_counter()-t
    def verified(*args,**kwargs):
        nonlocal accumulated
        t=perf_counter()
        r=replay(*args,**kwargs)
        accumulated+=perf_counter()-t
        return r

    for period in range(1,361):
        with patch.object(installments,"finish",finish), patch.object(Timeline,"verified",verified):
            queries=0
            t=perf_counter()
            r=post(client,path,cmd("advance",revision,ledger_cursor=cursor))
            cost=perf_counter()-t
            elapsed+=cost
        revision,cursor=r["revision"],r["ledger_cursor"]
        assert r["month"]["installments"][0]["outcome"]=="executed"
        if period in (12,60,120,360):
            metrics=[period,round(elapsed,2),round(accumulated,2),round(cost*1000,1),queries,round(last*1000,2)]
            for suffix in ("/overview",f"/portfolio?revision={revision}",f"/performance?revision={revision}&limit=12"):
                queries=0
                t=perf_counter()
                read(client,path+suffix)
                metrics.extend([round((perf_counter()-t)*1000,1),queries])
            with app.state.engine.connect() as db:
                size=db.scalar(text("SELECT sum(pg_column_size(c)) FROM simulation_checkpoints c WHERE simulation_id=:id"),{"id":path.split("/")[-1]})
            print("MARK",*metrics,cursor,int(size),peak_mb(),flush=True)
    assert read(client,path)["state"]=="completed"
