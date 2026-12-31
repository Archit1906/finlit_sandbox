from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from sqlalchemy.exc import SQLAlchemyError

from app.engines import market_data
from app.schemas.market_data import Series
from app.engines import debt, health, timeline, overview
from app.schemas.planning import Amount
from app.schemas.simulations import (
    DecisionPreview, EventStatement, PendingReceipt, Resolve, DebtCommand, DebtStatement,
    Advance, BudgetCommand, BudgetStatement, Choose, Configure, Control, Create, Detail, Fork, GoalPlan,
    MonthlyReceipt, Move, Movement, Page, Receipt, ReservePlan, SavingsStatement, Statement,
)
from app.schemas.investments import Portfolio, Performance
from app.schemas.execution import Order, Confirm, Quote, Sip, SipConfirm
from app.services import simulations, investments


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
           command: SipConfirm | Confirm | Resolve | DebtCommand | Control | Choose | Fork | Configure | BudgetCommand | GoalPlan | ReservePlan | Move | Advance) -> PendingReceipt | MonthlyReceipt | Receipt:
    return simulations.mutate(request, response, command, simulation)


@router.get("/{simulation}/preview")
def preview(request: Request, response: Response, simulation: UUID,
            revision: int = Query(ge=0, le=9223372036854775806)) -> DecisionPreview | EventStatement | DebtStatement | SavingsStatement | BudgetStatement | Statement:
    return simulations.preview(request, response, simulation, revision)


@router.get("/{simulation}/months")
def months(request: Request, response: Response, simulation: UUID,
           revision: int | None = Query(None, ge=0), before: int = Query(1201, ge=1, le=1201), limit: int = Query(12, ge=1, le=60)) -> list[MonthlyReceipt]:
    return simulations.months(request, response, simulation, before, limit, revision=revision)


@router.get("/{simulation}/savings")
def savings_history(request: Request, response: Response, simulation: UUID,
                    revision: int | None = Query(None, ge=0), offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100)) -> list[Movement]:
    return simulations.months(request, response, simulation, offset, limit, transfers=True, revision=revision)


@router.get("/{simulation}/emi")
def loan_preview(request: Request, response: Response, simulation: UUID, principal: Amount,
                 annual: Amount, revision: int | None = Query(None, ge=0), tenure: int = Query(ge=1, le=600)):
    data = simulations.read(request, response, simulation)
    if revision is not None and data["revision"] != revision:
        raise HTTPException(409, "Session changed. Reopen the session.")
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


@router.get("/{simulation}/overview")
def dashboard(request: Request, response: Response, simulation: UUID):
    return simulations.overview(request, response, simulation)


@router.get("/{simulation}/transactions")
def transactions(request: Request, response: Response, simulation: UUID,
                 revision: int = Query(ge=0), before: int | None = Query(None, ge=1),
                 limit: int = Query(20, ge=1, le=60)):
    return simulations.analysis(request, response, simulation, revision, overview.transactions,
                                before=before, limit=limit)


@router.get("/{simulation}/statements")
def statements(request: Request, response: Response, simulation: UUID, revision: int = Query(ge=0),
               before: int = Query(1201, ge=1, le=1201), limit: int = Query(12, ge=1, le=60)):
    rows = simulations.months(request, response, simulation, before, limit, revision=revision)
    return [dict(row, month=overview.breakdown(row["month"])) for row in rows]


@router.get("/{simulation}/observations/{instrument}")
def observations(request: Request, response: Response, simulation: UUID, instrument: str,
                 revision: int = Query(ge=0), days: int = Query(30, ge=1, le=90)) -> Series:
    if instrument not in market_data.SPECS:
        raise HTTPException(404, "Unknown instrument.")
    return simulations.analysis(request, response, simulation, revision,
                                market_data.session_series, key=instrument, days=days)


@router.get("/{simulation}/portfolio")
def portfolio(request: Request, response: Response, simulation: UUID,
              revision: int = Query(ge=0), before: int | None = Query(None, ge=1),
              limit: int = Query(20, ge=1, le=60)) -> Portfolio:
    return investments.portfolio(request, response, simulation, revision, before, limit)


@router.post("/{simulation}/investment-preview")
def investment_preview(request: Request,response: Response,simulation: UUID,command: Order | Sip) -> Quote:
    return investments.preview(request,response,simulation,command)


@router.get("/{simulation}/performance")
def performance(request: Request,response: Response,simulation: UUID,
                revision: int=Query(ge=0,le=9223372036854775806),before: int | None=Query(None,ge=1),
                limit: int=Query(12,ge=1,le=36)) -> Performance:
    return investments.performance(request,response,simulation,revision,before,limit)
