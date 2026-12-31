"""Commands for account timelines. Engine-only events are excluded from HTTP."""
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, TypeAdapter, field_validator

from app.schemas.execution import Confirm, SipConfirm
from app.schemas.ledger import Cursor, Line, Money
from app.schemas.planning import Allocation, Amount, Input
from app.schemas.profiles import Difficulty

Status = Literal["created", "ready", "running", "paused", "decision_required", "completed", "archived"]
Choice = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,63}$")]


class Create(Input):
    action: Literal["create","create_events","create_invest","create_invest_events","create_invest_auto","create_invest_auto_events"]
    key: UUID
    profile_id: UUID
    profile_version: int = Field(strict=True, ge=1, le=2147483647)
    start_date: date

    @field_validator("start_date", mode="before")
    @classmethod
    def calendar(cls, value):
        if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
            raise ValueError("Use YYYY-MM-DD")
        return value


class Command(Input):
    key: UUID
    revision: Cursor


class Control(Command):
    action: Literal["prepare", "start", "pause", "resume", "archive"]


class Decision(Input):
    id: UUID
    options: list[Choice] = Field(min_length=2, max_length=64)

    @field_validator("options")
    @classmethod
    def distinct(cls, values):
        if len(values) != len(set(values)):
            raise ValueError("Duplicate option")
        return values


class Obligation(Input):
    id: UUID
    amount_inr: Money
    due: date


class Require(Command):
    action: Literal["require"]
    decision: Decision
    obligations: list[Obligation]


class Complete(Command):
    action: Literal["complete"]


class Choose(Command):
    action: Literal["choose"]
    decision_id: UUID
    choice: Choice


class Fork(Command):
    action: Literal["fork"]
    checkpoint: Cursor
    decision_id: UUID
    alternative: Choice


IncomeType = Literal["salary", "freelance", "business", "other"]
Classification = Literal["essential", "discretionary"]
Category = Literal["rent", "electricity", "water", "internet", "mobile plans", "transportation",
                   "groceries", "subscriptions", "education", "healthcare", "other"]
Period = Annotated[int, Field(strict=True, ge=1, le=1200)]


class Item(Input):
    name: str = Field(min_length=1, max_length=60, pattern=r"^[^\x00-\x1f]+$")
    category: Category
    classification: Classification
    amount: Amount
    start: Period
    end: Period | None
    active: bool = Field(strict=True)
    indexed: bool = Field(strict=True)
    allocation: Literal["included", "additional"]


class Scheduled(Item):
    id: UUID
    created_revision: Cursor
    updated_revision: Cursor


class Configure(Command):
    action: Literal["configure"]
    income_type: IncomeType
    item: Item | None = None
    item_id: UUID | None = None
    confirm_additional: bool = Field(default=False, strict=True)


class Advance(Command):
    action: Literal["advance"]
    ledger_cursor: Cursor


class MappedAllocation(Allocation):
    source: str | None = Field(default=None, max_length=36)


class BudgetCommand(Command):
    action: Literal["budget"]
    row_id: UUID | None = None
    allocation: MappedAllocation | None = None


class ReservePlan(Command):
    action: Literal["reserve_plan"]
    target: Amount | None
    months: int | None = Field(strict=True, ge=1, le=1200)
    monthly: Amount
    general: Amount


class GoalPlan(Command):
    action: Literal["goal"]
    goal_id: UUID | None = None
    name: str = Field(max_length=48, pattern=r"^[^\x00-\x1f]+$")
    target: Amount
    monthly: Amount
    priority: int = Field(strict=True, ge=1, le=999)
    deadline: date | None
    status: Literal["active", "paused", "archived"]


Bucket = Literal["emergency", "goals", "savings"]


class Move(Command):
    action: Literal["move"]
    ledger_cursor: Cursor
    bucket: Bucket
    goal_id: UUID | None = None
    amount: Amount
    direction: Literal["deposit", "withdraw"]
    confirmed: bool = Field(strict=True)


class Financial(Command):
    ledger_cursor: Cursor
    confirmed: bool = Field(strict=True)


class Loan(Financial):
    action: Literal["loan"]
    category: Literal["personal", "vehicle", "home", "education", "emergency"]
    funding: Literal["borrow", "opening"]
    principal: Amount
    annual: Amount
    tenure: int = Field(strict=True, ge=1, le=600)
    automatic: bool = Field(strict=True)


class Card(Financial):
    action: Literal["card"]
    name: str = Field(max_length=48, pattern=r"^[^\x00-\x1f]+$")
    limit: Amount
    annual: Amount
    percent: Amount = "5"
    floor: Amount = "500"
    automatic: bool = Field(strict=True)


class Purchase(Financial):
    action: Literal["purchase"]
    contract: UUID
    amount: Amount
    description: str = Field(max_length=80, pattern=r"^[^\x00-\x1f]+$")


class Repayment(Financial):
    action: Literal["repay"]
    contract: UUID
    mode: Literal["full", "minimum", "partial"]
    amount: Amount | None = None


class CloseCard(Financial):
    action: Literal["close_card"]
    contract: UUID


class Resolve(Command):
    action: Literal["resolve_event"]
    ledger_cursor: Cursor
    decision_id: UUID
    choice: Choice
    confirmed: bool = Field(strict=True)


DebtCommand = Loan | Card | Purchase | Repayment | CloseCard
parse = TypeAdapter(Annotated[SipConfirm | Confirm | Resolve | DebtCommand | Move | ReservePlan | GoalPlan | BudgetCommand | Configure | Advance | Create | Control | Require | Complete | Choose | Fork, Field(discriminator="action")])


class Receipt(Input):
    id: UUID
    revision: int


class Summary(Receipt):
    profile_id: UUID
    profile_version: int
    name: str
    book_id: UUID
    simulation_type: Literal["financial_life"]
    start_date: date
    current_date: date
    duration_days: int
    difficulty: Difficulty | None = None  # Historical metadata only
    state: Status
    created_at: datetime
    updated_at: datetime
    parent_id: UUID | None
    fork_checkpoint: int | None
    original_decision: UUID | None
    original_choice: str | None
    alternative: str | None


class Page(Input):
    items: list[Summary]
    next_before: UUID | None


class Hold(Input):
    id: UUID
    commodity: str
    remaining: str


class Checkpoint(Input):
    revision: int
    state: Status
    current_date: date
    period: int
    ledger_cursor: int
    balances: list[Line]
    reservations: list[Hold]
    pending_decision: Decision | None
    obligations: list[Obligation]
    decisions: dict[str, str]
    versions: dict[str, str]
    seed: str
    random_state: dict[str, str]
    profile_id: UUID
    profile_version: int
    book_id: UUID


class Clock(Input):
    model_config = {"frozen": True}
    start_date: date
    end_exclusive: date
    duration_days: int
    current_date: date
    current_period: int | None
    next_boundary: date | None
    completed_periods: int
    remaining_periods: int
    total_periods: int
    progress_percent: str
    annual_percent: str
    monthly_factor: str


class ClockCheckpoint(Checkpoint):
    clock: Clock


class Due(Input):
    source: str
    due_period: int
    name: str
    category: Category
    classification: Classification
    allocation: Literal["baseline", "included", "additional"]
    amount: Money


class Expense(Due):
    paid: Money
    unpaid: Money
    skipped: Money
    posting: UUID | None


class Totals(Input):
    scheduled: Money
    essential: Money
    discretionary: Money
    recurring: Money
    paid: Money
    skipped: Money


class Statement(Totals):
    period: int
    start: date
    end: date
    days: int
    full_days: int
    price_index: str
    opening: Money
    closing: Money
    income_type: IncomeType
    income_base: Money
    income: Money
    income_key: UUID | None
    cumulative_income: Money
    expenses: list[Expense]
    outstanding: Money
    net: str
    cumulative: Totals


class Assumptions(Input):
    income: Money
    essential: Money
    discretionary: Money
    debt: Money


class MonthlyCheckpoint(ClockCheckpoint):
    assumptions: Assumptions
    income_type: IncomeType
    schedule: list[Scheduled]
    arrears: list[Due]
    cumulative_income: Money
    month: Statement | None


class PlanRow(MappedAllocation):
    id: UUID


class PlanTotals(Input):
    version: int
    effective: int
    income: Money
    expenses: Money
    transfers: Money
    allocated: Money
    unallocated: str
    planned_net: str


class SimulationBudget(PlanTotals):
    rows: list[PlanRow]


class ComparedRow(PlanRow):
    actual: Money
    remaining: str
    over: Money
    utilization: str | None


class BudgetResult(PlanTotals):
    rows: list[ComparedRow]
    unbudgeted: Money
    settled_arrears: Money
    current_paid: Money
    remaining: str
    over: Money
    assignments: list[UUID | None]


class BudgetStatement(Statement):
    budget: BudgetResult


class BudgetCheckpoint(MonthlyCheckpoint):
    budget: SimulationBudget
    month: BudgetStatement | None


class Target(Input):
    target: Money
    balance: Money
    monthly: Money
    remaining: Money
    progress: str | None


class GoalView(Target):
    id: UUID
    name: str
    priority: int
    deadline: date | None
    overdue: bool
    status: Literal["active", "paused", "completed", "archived"]
    created_revision: int
    created_date: date


class Movement(Input):
    posting: UUID
    period: int
    date: date
    direction: Literal["deposit", "withdraw"]
    bucket: Bucket
    goal_id: UUID | None
    label: str
    amount: Money
    automatic: bool


class Funds(Input):
    bank: Money
    savings: Money
    unallocated: Money
    earmarked: Money
    settled: Money
    net_worth: str
    reserved: Money
    emergency: Target
    months: int | None
    general: Money
    goals: list[GoalView]
    manual: dict[str, Money]
    withdrawals: Money


class SavingsStatement(BudgetStatement):
    funds: Funds
    movements: list[Movement]
    scheduled_savings: Money
    manual_savings: Money
    withdrawals: Money


class SavingsCheckpoint(BudgetCheckpoint):
    funds: Funds
    movements: list[Movement]
    suggestions: list[str]
    month: SavingsStatement | None


class DebtView(Input):
    unassigned: Money
    principal: Money
    interest: Money
    liabilities: Money
    dues: Money
    streak: int
    warnings: list[str]
    accounts: list[dict]
    activity: list[dict]


class DebtStatement(SavingsStatement):
    installments: list[dict] | None = Field(None, exclude_if=lambda x: x is None)
    debt: DebtView
    financing: Money
    principal_paid: Money
    interest_paid: Money
    accrued: Money
    purchases: Money
    scheduled_paid: Money
    cash_surplus: str


class DebtCheckpoint(SavingsCheckpoint):
    debt: DebtView
    transactions: list[dict]


class DebtMonthCheckpoint(DebtCheckpoint):
    month: DebtStatement | None


class EventStatement(DebtStatement):
    event: dict
    recovery: list[dict]
    settlement_opening: Money
    event_financing: Money
    refund: Money
    income_loss: Money


class EventCheckpoint(DebtMonthCheckpoint):
    month: EventStatement | None
    pending: dict | None
    recovery: list[dict]
    reduced_period: int | None


class DecisionPreview(Statement):
    debt: DebtView
    event: dict
    stage: Literal["event_decision"]
    settlement_opening: Money
    refund: Money
    income_loss: Money
    event_financing: Money
    financing: Money
    principal_paid: Money
    interest_paid: Money
    accrued: Money
    purchases: Money
    scheduled_paid: Money
    cash_surplus: str


class PendingReceipt(Receipt):
    digest: str
    ledger_cursor: int
    pending: dict


class MonthlyReceipt(Receipt):
    digest: str
    ledger_cursor: int
    month: EventStatement | DebtStatement | SavingsStatement | BudgetStatement | Statement


class Detail(Summary):
    checkpoint: EventCheckpoint | DebtMonthCheckpoint | SavingsCheckpoint | BudgetCheckpoint | MonthlyCheckpoint | ClockCheckpoint | Checkpoint
    digest: str
