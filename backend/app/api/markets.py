from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.services.access import Credentials
from app.schemas.markets import Command, Market
from app.services.markets import execute

router = APIRouter(prefix="/markets", tags=["paper markets"])


def dispatch(request, response, market, command=None):
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return execute(request.app.state.engine, Credentials(request, response, command is None), market, command)
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Practice storage unavailable. Check PostgreSQL migrations.") from exc


@router.get("/{market}")
def read(request: Request, response: Response, market: Market):
    return dispatch(request, response, market)


@router.post("/{market}")
def write(request: Request, response: Response, market: Market, command: Command):
    return dispatch(request, response, market, command)
