"""Daily market references. The session clock is the sole private time input."""
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal as D, ROUND_HALF_EVEN, localcontext
from hashlib import sha256
import json
from typing import Protocol

from app.repositories.catalogue import V1
from app.schemas.market_data import Manifest, Observation, Series

IST = timezone(timedelta(hours=5, minutes=30))
DAY = timedelta(days=1)
ITEMS = {i.id:i for i in V1}
# Observation kind, base INR, jitter in basis points
SPECS = {"edu-001": ("close", 800, 200), "edu-002": ("NAV", 100, 60),
         "edu-003": ("close", 250, 100), "edu-004": ("offer", 1000, 0),
         "edu-005": ("clean price", 1000, 30), "edu-006": ("per gram", 6000, 100)}
SYNTHETIC = Manifest(version="fictional-inr-v1", source="cycle-v1", mode="synthetic",
                     licence="Original fictional examples", instruments=tuple(SPECS),
                     first=date(1900,1,1), last=date(2299,12,31))


def fingerprint(data):
    return sha256(json.dumps(data, sort_keys=True, separators=(",",":"),
                             allow_nan=False).encode()).hexdigest()


def checksum(row):
    return fingerprint(row.model_dump(mode="json", exclude={"checksum"}))


def terms(key):
    item = ITEMS[key]
    if key == "edu-004":
        return f"{item.interest} · {item.maturity}"
    if key == "edu-005":
        return f"INR {item.face_value} · {item.coupon} coupon · {item.maturity}"
    return None


def schedule(manifest, key, day):
    if key == "edu-004":
        effective = release = time.min
    elif day.weekday() >= 5 or (day.month, day.day) == (1,1) or day in manifest.calendar.holidays:
        return None
    elif key == "edu-002":
        effective, release = time(18), time(21)
    else:
        effective, release = time(15,30), time(16)
    return datetime.combine(day, effective, IST), datetime.combine(day, release, IST)


class Provider(Protocol):
    manifest: Manifest

    def eligible(self, key: str, day: date, cutoff: datetime) -> Observation | None: ...


class Synthetic:
    manifest = SYNTHETIC

    def eligible(self, key, day, cutoff):
        if not self.manifest.first <= day <= self.manifest.last:
            return None
        times = schedule(self.manifest, key, day)
        if not times or times[1] > cutoff:
            return None
        kind, base, spread = SPECS[key]
        revision = f"cycle-v1/{key}/{day}"
        with localcontext() as ctx:
            ctx.prec = 40
            ctx.rounding = ROUND_HALF_EVEN
            value = D(base)
            if spread:
                phase = (day - SYNTHETIC.first).days % 120
                trend = phase*20 if phase < 50 else (1000-(phase-50)*80 if phase < 60
                                                      else (120-phase)*D(200)/60)
                jitter = int(sha256(revision.encode()).hexdigest(),16) % (2*spread+1) - spread
                value *= 1 + (D(trend)+jitter)/10000
            price = str(value.quantize(D("0.01")))
        row = Observation(instrument=key, kind=kind, effective=times[0], published=times[1],
                          source=self.manifest.source, dataset=self.manifest.version,
                          value=price, terms=terms(key), provenance="Original synthetic scenario",
                          revision=revision, checksum="0"*64)
        return row.model_copy(update={"checksum":checksum(row)})


def resolve(provider: Provider, key: str, cutoff: datetime, days: int) -> Series:
    if not cutoff.tzinfo or not 1 <= days <= 90:
        raise ValueError("Expected aware cutoff and 1–90 days")
    cutoff = cutoff.astimezone(IST)
    m = provider.manifest
    day = cutoff.date()
    result = dict(instrument=key, manifest=m, cutoff=cutoff)
    if key not in m.instruments or not m.first <= day <= m.last:
        return Series(**result, status="outside coverage", latest=None, observations=(), gaps=())
    today = schedule(m, key, day)
    status = "closed" if not today else ("awaiting publication" if today[1] > cutoff else "available")
    start = max(m.first, day - (days-1)*DAY)
    points, gaps = [], []
    latest = None
    # Extend only until the first scheduled published day, never across a data hole.
    found = False
    while day >= m.first and (day >= start or not found):
        times = schedule(m, key, day)
        if times and times[1] <= cutoff:
            item = provider.eligible(key, day, cutoff)
            if not found:
                latest, found = item, True
            if item is None:
                gaps.append(day)
            elif day >= start:
                points.append(item)
        day -= DAY
    if gaps and latest is None:
        status = "missing observation"
    return Series(**result, status=status, latest=latest, observations=tuple(reversed(points)),
                  gaps=tuple(reversed(gaps)))


def session_series(header, rows, journal, key, days):
    current = date.fromisoformat(rows[-1]["snapshot"]["current_date"])
    last = header["start_date"] + DAY * (header["setup"]["duration_days"]-1)
    return resolve(Synthetic(), key, datetime.combine(min(current,last), time.min, IST), days)


def published_reference(key: str, when: datetime) -> Observation | None:
    """Use the exact scheduled vintage for both orders and valuation."""
    when = when.astimezone(IST)
    point = resolve(Synthetic(), key, when, 1).latest
    if (not point or point.instrument != key or point.dataset != SYNTHETIC.version
            or point.published > when or point.effective > when or point.checksum != checksum(point)):
        return None
    day = when.date()
    while day >= SYNTHETIC.first:
        times = schedule(SYNTHETIC, key, day)
        if times and times[1] <= when:
            return point if (point.effective, point.published) == times else None
        day -= DAY
    return None
