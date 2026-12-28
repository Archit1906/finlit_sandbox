from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.schemas.simulations import (
    Advance, BudgetCommand, BudgetStatement, Choose, Configure, Control, Create, Detail, Fork, GoalPlan,
    MonthlyReceipt, Move, Movement, Page, Receipt, ReservePlan, SavingsStatement, Statement,
)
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
def update(request: Request, response: Response, simulation: UUID,
           command: Control | Choose | Fork | Configure | BudgetCommand | GoalPlan | ReservePlan | Move | Advance) -> MonthlyReceipt | Receipt:
    return simulations.mutate(request, response, command, simulation)


@router.get("/{simulation}/preview")
def preview(request: Request, response: Response, simulation: UUID,
            revision: int = Query(ge=0, le=9223372036854775806)) -> SavingsStatement | BudgetStatement | Statement:
    return simulations.preview(request, response, simulation, revision)


@router.get("/{simulation}/months")
def months(request: Request, response: Response, simulation: UUID,
           before: int = Query(1201, ge=1, le=1201), limit: int = Query(12, ge=1, le=60)) -> list[MonthlyReceipt]:
    return simulations.months(request, response, simulation, before, limit)


@router.get("/{simulation}/savings")
def savings_history(request: Request, response: Response, simulation: UUID,
                    offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100)) -> list[Movement]:
    return simulations.months(request, response, simulation, offset, limit, transfers=True)
