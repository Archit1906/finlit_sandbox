from hashlib import sha256
from secrets import token_urlsafe

from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.schemas.markets import Command, Market
from app.services.markets import execute

router = APIRouter(prefix="/markets", tags=["paper markets"])


def dispatch(request, response, market, command=None):
    token = request.cookies.get("finlit_practice")
    if not token:
        if command:
            raise HTTPException(403, "Open a practice account first.")
        token = token_urlsafe(32)
        response.set_cookie("finlit_practice", token, max_age=2592000,
                            httponly=True, secure=request.app.state.production, samesite="strict")
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return execute(request.app.state.engine, sha256(token.encode()).hexdigest(), market, command)
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Practice storage unavailable. Check PostgreSQL migrations.") from exc


@router.get("/{market}")
def read(request: Request, response: Response, market: Market):
    return dispatch(request, response, market)


@router.post("/{market}")
def write(request: Request, response: Response, market: Market, command: Command):
    return dispatch(request, response, market, command)
