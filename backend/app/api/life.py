from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import Field
from sqlalchemy.exc import SQLAlchemyError

from app.services.access import Credentials
from app.schemas.planning import Amount, Input
from app.services.life import execute

router = APIRouter(prefix="/life", tags=["life"])


class Start(Input):
    action: Literal["open"]
    name: str = Field(max_length=48, pattern=r"\S")
    source: Literal["example", "Financial life"]
    cash: Amount = "0"
    debt: Amount = "0"


class ProfileStart(Input):
    action: Literal["open"]
    source: Literal["account"]
    name: str = Field(max_length=48, pattern=r"\S")
    profile_id: UUID
    version: int = Field(strict=True, ge=1, le=2147483647)


class Move(Input):
    action: Literal["advance", "savings", "sale", "credit", "loan"]
    revision: int = Field(strict=True, ge=0)
    key: UUID


class Inspect(Input):
    action: Literal["inspect"] = "inspect"


class Library(Input):
    action: Literal["library"] = "library"


class Fork(Input):
    action: Literal["fork"] = "fork"
    key: UUID
    revision: int = Field(strict=True, ge=0)
    choice: Literal["savings", "sale", "credit", "loan"]


def dispatch(request, response, run_id=None, command=None):
    response.headers["Cache-Control"] = "private, no-store"
    try:
        return execute(request.app.state.engine, Credentials(request, response, run_id is None), run_id, command)
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Simulation storage unavailable. Check PostgreSQL and migrations.") from exc


@router.get("")
def index(request: Request, response: Response):
    return dispatch(request, response)


@router.get("/library")
def library(request: Request, response: Response):
    return dispatch(request, response, command=Library())


@router.get("/{run_id}")
def read(request: Request, response: Response, run_id: UUID):
    return dispatch(request, response, run_id)


@router.post("/{run_id}")
def update(request: Request, response: Response, run_id: UUID, command: Start | ProfileStart | Move):
    return dispatch(request, response, run_id, command)


@router.get("/{run_id}/insights")
def report(request: Request, response: Response, run_id: UUID):
    return dispatch(request, response, run_id, Inspect())


@router.post("/{run_id}/insights")
def fork(request: Request, response: Response, run_id: UUID, command: Fork):
    return dispatch(request, response, run_id, command)
