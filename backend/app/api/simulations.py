from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.engines import debt, health, timeline
from app.schemas.planning import Amount
from app.schemas.simulations import (
    DecisionPreview, EventStatement, PendingReceipt, Resolve, DebtCommand, DebtStatement,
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
           command: Resolve | DebtCommand | Control | Choose | Fork | Configure | BudgetCommand | GoalPlan | ReservePlan | Move | Advance) -> PendingReceipt | MonthlyReceipt | Receipt:
    return simulations.mutate(request, response, command, simulation)


@router.get("/{simulation}/preview")
def preview(request: Request, response: Response, simulation: UUID,
            revision: int = Query(ge=0, le=9223372036854775806)) -> DecisionPreview | EventStatement | DebtStatement | SavingsStatement | BudgetStatement | Statement:
    return simulations.preview(request, response, simulation, revision)


@router.get("/{simulation}/months")
def months(request: Request, response: Response, simulation: UUID,
           before: int = Query(1201, ge=1, le=1201), limit: int = Query(12, ge=1, le=60)) -> list[MonthlyReceipt]:
    return simulations.months(request, response, simulation, before, limit)


@router.get("/{simulation}/savings")
def savings_history(request: Request, response: Response, simulation: UUID,
                    offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100)) -> list[Movement]:
    return simulations.months(request, response, simulation, offset, limit, transfers=True)


@router.get("/{simulation}/emi")
def loan_preview(request: Request, response: Response, simulation: UUID, principal: Amount,
                 annual: Amount, tenure: int = Query(ge=1, le=600)):
    data = simulations.read(request, response, simulation)
    if "debt" not in data["checkpoint"]:
        raise HTTPException(409, "Create a new debt-enabled simulation.")
    try:
        return debt.projection(principal, annual, tenure)
    except ValueError as exc:
        raise HTTPException(422, "Enter a positive amount and a rate from 0 to 100.") from exc


@router.get("/{simulation}/timeline")
def activity(request: Request, response: Response, simulation: UUID,
             period: int | None = Query(None, ge=0, le=1201),
             category: str | None = Query(None, pattern="^("+"|".join(timeline.CATEGORIES)+")$"),
             revision: int | None = Query(None, ge=0), entry: UUID | None = None,
             offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=60)):
    return simulations.analysis(request, response, simulation, revision, timeline.page,
                                period=period, category=category, offset=offset, limit=limit, entry=entry)


@router.get("/{simulation}/health")
def health_history(request: Request, response: Response, simulation: UUID,
                   revision: int | None = Query(None, ge=0), before: int | None = Query(None, ge=1, le=1201),
                   limit: int = Query(12, ge=1, le=60)):
    return simulations.analysis(request, response, simulation, revision, health.page, before=before, limit=limit)
