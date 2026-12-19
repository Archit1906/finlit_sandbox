from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.schemas.simulations import Choose, Control, Create, Detail, Fork, Page, Receipt
from app.services import simulations


def storage():
    try:
        yield
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Simulation storage unavailable.") from exc


router = APIRouter(prefix="/account/simulations", tags=["saved timelines"], dependencies=[Depends(storage)])


@router.get("")
def index(request: Request, response: Response, before: UUID | None = None,
          limit: int = Query(20, ge=1, le=100)) -> Page:
    return simulations.library(request, response, before, limit)


@router.post("")
def create(request: Request, response: Response, command: Create) -> Receipt:
    return simulations.mutate(request, response, command)


@router.get("/{simulation}")
def detail(request: Request, response: Response, simulation: UUID,
           through: int | None = Query(None, ge=0, le=9223372036854775807)) -> Detail:
    return simulations.read(request, response, simulation, through)


@router.post("/{simulation}")
def update(request: Request, response: Response, simulation: UUID, command: Control | Choose | Fork) -> Receipt:
    return simulations.mutate(request, response, command, simulation)
