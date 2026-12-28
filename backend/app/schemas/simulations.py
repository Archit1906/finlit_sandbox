"""Commands for account timelines. Engine-only events are excluded from HTTP."""
from datetime import date, datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, TypeAdapter, field_validator

from app.schemas.ledger import Cursor, Line, Money
from app.schemas.planning import Input
from app.schemas.profiles import Difficulty

Status = Literal["created", "ready", "running", "paused", "decision_required", "completed", "archived"]
Choice = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_]{0,63}$")]


class Create(Input):
    action: Literal["create"]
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


parse = TypeAdapter(Annotated[Create | Control | Require | Complete | Choose | Fork, Field(discriminator="action")])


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


class Detail(Summary):
    checkpoint: ClockCheckpoint | Checkpoint
    digest: str
