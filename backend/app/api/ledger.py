from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.schemas.ledger import JournalView
from app.schemas.markets import Market
from app.services.access import Credentials
from app.services.ledger_adapters import read

router = APIRouter(prefix="/ledger", tags=["verified journals"])


def window(through: int | None = Query(None, ge=0), after: int = Query(-1, ge=-1),
           limit: int = Query(100, ge=1, le=500)):
    return dict(through=through, after=after, limit=limit)


def dispatch(request, response, **kwargs):
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return read(request.app.state.engine, Credentials(request, response), **kwargs)
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Journal storage unavailable.") from exc


@router.get("/life/{run_id}", response_model=JournalView)
def life(request: Request, response: Response, run_id: UUID, page=Depends(window)):
    return dispatch(request, response, run_id=run_id, **page)


@router.get("/practice/{market}", response_model=JournalView)
def practice(request: Request, response: Response, market: Market, page=Depends(window)):
    return dispatch(request, response, market=market, **page)
