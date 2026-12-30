"""Public metadata only. No session, book or practice dependencies."""
from datetime import datetime

from app.engines.market_data import SPECS, SYNTHETIC, Synthetic, resolve
from app.schemas.market_data import Modes, Series
from fastapi import APIRouter, HTTPException, Query

from app.repositories.catalogue import CAPABILITIES, CURRENT
from app.schemas.catalogue import Capabilities, Category, Page, Revision

router = APIRouter(prefix="/catalogue", tags=["catalogue"])


@router.get("/capabilities")
def capabilities() -> Capabilities:
    return CAPABILITIES


@router.get("")
def instruments(category: Category | None = None, q: str = Query("", max_length=80),
                offset: int = Query(0, ge=0, le=100000), limit: int = Query(20, ge=1, le=50)) -> Page:
    matches = CURRENT.search(category, q)
    return Page(**CAPABILITIES.model_dump(), items=matches[offset:offset+limit],
                total=len(matches), offset=offset, limit=limit)


@router.get("/data")
def modes() -> Modes:
    return Modes(synthetic=SYNTHETIC)


@router.get("/data/{instrument}")
def observations(instrument: str, cutoff: datetime, days: int = Query(30, ge=1, le=90)) -> Series:
    if instrument not in SPECS:
        raise HTTPException(404, "Unknown instrument.")
    if not cutoff.tzinfo or not 2 <= cutoff.year <= 9998:
        raise HTTPException(422, "Expected a dated cutoff with timezone.")
    return resolve(Synthetic(), instrument, cutoff, days)


@router.get("/{version}/{instrument_id}")
def detail(version: str, instrument_id: str) -> Revision:
    for item in CURRENT.revisions:
        if (version, instrument_id) == (item.version, item.id):
            return item
    raise HTTPException(404, "Unknown instrument revision.")
