from datetime import datetime, date
from decimal import Decimal
import pytest

from app.engines.market_data import IST, SYNTHETIC, Synthetic, resolve, fingerprint
from app.services.market_data import Archive
from test_identity import app, browser, login
from test_cashflow import session, start, advance
from test_simulations import read

NAV = "edu-002"
MON = date(2028,1,3)


def at(day, hour=0):
    return datetime(2028,1,day,hour,tzinfo=IST)


def fixture():
    manifest = SYNTHETIC.model_dump(mode="json")
    manifest.update(first="2028-01-03", last="2028-01-09", version="fixture-1",
                    mode="historical", source="fictional archive", instruments=[NAV])
    first = dict(instrument=NAV, kind="NAV", source=manifest["source"], dataset="fixture-1",
                 effective=at(3,18).isoformat(), published=at(3,21).isoformat(), value="102.00",
                 provenance="Original fictional test only", revision="a", currency="INR",
                 terms=None, bar=None, replaces=None)
    correction = dict(first, published=at(4,12).isoformat(), value="99.00", revision="b", replaces="a")
    for row in first, correction:
        row["checksum"] = fingerprint(row)
    return dict(manifest=manifest, records=[first,correction])


def approved(data):
    m = data["manifest"]
    return Archive({(m["source"],m["licence"],m["version"]):fingerprint(data)})


def test_vintage():
    data = fixture()
    archive = approved(data)
    vintage = archive.ingest(data)
    assert archive.get("fixture-1") is archive.ingest(data)
    assert vintage.count == 2
    assert resolve(vintage,NAV,at(3,20),5).latest is None
    assert resolve(vintage,NAV,at(4,11),5).latest.revision == "a"
    assert resolve(vintage,NAV,at(4,12),5).latest.revision == "b"
    missing = resolve(vintage,NAV,at(5),5)
    assert missing.latest is None and missing.gaps == (date(2028,1,4),)
    assert resolve(vintage,"edu-001",at(4),5).latest is None
    assert resolve(vintage,NAV,at(10),1).status == "outside coverage"
    data["manifest"]["version"] = "other"
    with pytest.raises(ValueError):
        archive.ingest(data)
    with pytest.raises(KeyError):
        archive.get("other")


@pytest.mark.parametrize("change", [
    {"value":v} for v in ("0.00","NaN","-1.00","1.234","Infinity",1.2)
]+[{"currency":"USD"},{"published":at(3,17).isoformat()},{"instrument":"edu-006"},
   {"provenance":""},{"kind":"close"},{"replaces":"unknown"},{"source":"unknown"}])
def test_bad_import(change):
    data = fixture()
    row = data["records"][0]
    del row["checksum"]
    row.update(change)
    row["checksum"] = fingerprint(row)
    archive = approved(data)
    with pytest.raises(ValueError):
        archive.ingest(data)
    with pytest.raises(KeyError):
        archive.get("fixture-1")


def test_duplicate_tamper_and_authorization():
    data = fixture()
    with pytest.raises(ValueError):
        Archive({}).ingest(data)
    data["records"].append(data["records"][0])
    with pytest.raises(ValueError):
        approved(data).ingest(data)
    data = fixture()
    data["records"][0]["value"] = "101.00"
    with pytest.raises(ValueError):
        approved(data).ingest(data)


def test_calendar_and_generator():
    p = Synthetic()
    expected = resolve(p,NAV,at(3,21),30)
    assert expected.latest.effective == at(3,18)
    assert resolve(p,NAV,at(3,20),1).latest.effective.date() < MON
    assert resolve(p,NAV,at(8),5).status == "closed"
    assert resolve(p,"edu-001",at(1),1).status == "closed"
    for key in reversed(SYNTHETIC.instruments):
        far = resolve(p,key,datetime(2299,12,31,tzinfo=IST),90)
        assert 0 < len(far.observations) <= 90
        assert all(Decimal(o.value)>0 and o.effective<=o.published<=far.cutoff for o in far.observations)
        assert (len({o.value for o in far.observations})==1) == (key=="edu-004")
    assert resolve(p,NAV,at(3,21),30) == expected
    assert resolve(p,NAV,at(4),1).latest == expected.latest


def test_session_clock(app):
    c,path,*_ = session(app)
    initial = start(c,path)
    root = "/api/v1/catalogue/data"
    assert read(c,root)["synthetic"]["version"] == SYNTHETIC.version
    assert c.get(root+"/"+NAV, params={"cutoff":"2028-01-03T20:00"}).status_code == 422
    for days in (0,91):
        assert c.get(root+"/"+NAV, params={"cutoff":at(4).isoformat(),"days":days}).status_code == 422
    assert read(c,root+"/"+NAV+"?cutoff=2028-01-03T16:00:00Z")["latest"]["revision"].endswith("/2028-01-03")
    url = path+"/observations/"+NAV+"?revision="
    other = browser(app)
    login(other)
    assert other.get(url+"2").status_code == 404
    first = read(c,url+"2&cutoff=2299-01-01")
    assert first["cutoff"] == at(1).isoformat()
    assert read(c,path)==initial
    c.post(path,json=advance(initial)).raise_for_status()
    assert c.get(url+"2").status_code == 409
    assert read(c,url+"3")["cutoff"] == at(31).isoformat()


def test_configured_closure_and_bar():
    data = fixture()
    data["manifest"]["calendar"]["holidays"] = ["2028-01-04"]
    assert resolve(approved(data).ingest(data),NAV,at(4,22),5).status=="closed"
    data["manifest"]["instruments"] = ["edu-001"]
    row = data["records"][0]
    data["records"] = [row]
    row.update(instrument="edu-001",kind="close",effective=at(3,15).replace(minute=30).isoformat(),
               published=at(3,16).isoformat(),bar=dict(open="99.00",high="103.00",low="95.00",volume=100))
    del row["checksum"]
    row["checksum"] = fingerprint(row)
    historical = approved(data).ingest(data)
    assert resolve(historical,"edu-001",at(3,16),1).latest.bar.volume==100
    row["bar"]["high"] = "100.00"
    del row["checksum"]
    row["checksum"] = fingerprint(row)
    with pytest.raises(ValueError):
        approved(data).ingest(data)
