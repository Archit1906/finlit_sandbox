from decimal import Decimal
from hashlib import sha256
from secrets import token_urlsafe
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import Field
from sqlalchemy.exc import SQLAlchemyError

from app.engines import academy, mentor
from app.engines.quotes import CATALOG
from app.schemas.planning import Amount, Input
from app.services import debrief, learning

router = APIRouter(prefix="/education", tags=["education"])


class Attempt(Input):
    version: str = Field(max_length=32)
    question: str = Field(max_length=32)
    choice: int = Field(strict=True, ge=0)
    request_id: UUID


class Savings(Input):
    cash: Amount
    target: Amount
    monthly: Amount


class Ask(Input):
    run_id: UUID | None = None
    question: str = Field(default="", max_length=300)
    level: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"


def query(request, response, token, operation, *args):
    response.headers["Cache-Control"] = "private, no-store"
    if not token:
        raise HTTPException(404, "Session unavailable.")
    try:
        return operation(request.app.state.engine, sha256(token.encode()).hexdigest(), *args)
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Learning storage unavailable.") from exc


@router.get("/directory")
def directory():
    # Only public instrument identities and lesson terms, never quotes or answers.
    return [
        dict(section=market, code=symbol, label=f"{name} ({symbol})", terms=group)
        for market, rows in CATALOG.items() for symbol, name, group, *_ in rows
    ] + [
        dict(section="learn", code=key, label=value[0], terms=value[-1])
        for key, value in academy.LESSONS.items()
    ]


@router.get("/catalog")
def catalog(request: Request, response: Response):
    token = request.cookies.get("finlit_learning")
    if not token:
        token = token_urlsafe(32)
        response.set_cookie("finlit_learning", token, httponly=True, samesite="strict",
                            secure=request.app.state.production, max_age=2592000)
    return {**academy.catalog(), **query(request, response, token, learning.study)}


@router.post("/answer")
def answer(request: Request, response: Response, command: Attempt):
    return query(request, response, request.cookies.get("finlit_learning"), learning.study, command)


@router.post("/calculate")
def calculate(command: Savings):
    if Decimal(command.monthly) <= 0:
        raise HTTPException(422, "Monthly contributions must be positive.")
    return academy.calculate(command.cash, command.target, command.monthly)


@router.post("/mentor")
def ask(request: Request, response: Response, command: Ask):
    response.headers["Cache-Control"] = "private, no-store"
    data = query(request, response, request.cookies.get("finlit_life"),
                 learning.context, command.run_id) if command.run_id else None
    return dict(context=data, version=academy.VERSION,
                **mentor.respond(command.question, command.level, data))


@router.get("/debrief/{run_id}")
def download(request: Request, response: Response, run_id: UUID):
    data = query(request, response, request.cookies.get("finlit_life"), learning.context, run_id)
    if not data["complete"]:
        raise HTTPException(409, "Finish the exercise first.")
    return Response(debrief.render(data), media_type="application/pdf",
                    headers={"Content-Disposition": "attachment; filename=finlit-debrief.pdf",
                             "Cache-Control": "private, no-store"})
