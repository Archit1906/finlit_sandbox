from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator

from app.engines.planning import two_places
from app.schemas.planning import Allocation, Amount, Goal, Input

Persona = Literal["College student", "Fresh graduate", "Working professional",
                  "Freelancer", "Family breadwinner", "Entrepreneur", "Custom profile"]
Difficulty = Literal["Beginner", "Intermediate", "Advanced", "Expert"]
Risk = Literal["Low", "Moderate", "High"]
GoalChoice = Literal["Emergency fund", "Vehicle", "Home", "Debt repayment",
                     "Higher education", "Retirement"]


class ProfileData(Input):
    name: str = Field(max_length=40, pattern=r"\S")
    persona: Persona
    income: Amount
    savings: Amount
    essential: Amount
    discretionary: Amount
    debt: Amount
    risk: Risk
    difficulty: Difficulty | None = None  # Historical metadata only
    goals: list[GoalChoice] = Field(min_length=1, max_length=6)
    duration_days: int = Field(strict=True, ge=1, le=36500)
    assistance: Literal["Guided", "On demand", "Minimal"]

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        if not value.strip() or "\0" in value:
            raise ValueError("Enter a profile name")
        return value.strip()

    @field_validator("income", "savings", "essential", "discretionary", "debt")
    @classmethod
    def canonical(cls, value):
        return two_places(Decimal(value))

    @field_validator("goals")
    @classmethod
    def distinct(cls, value):
        if len(value) != len(set(value)):
            raise ValueError("Choose distinct goals")
        return value


class Budget(Input):
    allocations: list[Allocation] = Field(max_length=40)
    goals: list[Goal] = Field(max_length=20)

    @field_validator("allocations", "goals")
    @classmethod
    def distinct(cls, rows):
        labels = [r.category if isinstance(r, Allocation) else r.name for r in rows]
        if (any("\0" in label for label in labels) or
                len({label.strip().casefold() for label in labels}) != len(labels)):
            raise ValueError("Choose distinct labels")
        return rows


class Snapshot(Input):
    setup: ProfileData
    plan: Budget | None


class Version(Input):
    version: int = Field(strict=True, ge=1, le=2147483647)


class Record(Version, Snapshot):
    id: UUID
    state: Literal["available", "archived"]
    active: bool
    created_at: datetime
    updated_at: datetime
    used: bool


class History(Version, Snapshot):
    created_at: datetime


class Directory(Input):
    session_id: UUID
    profiles: list[Record]


class Create(Input):
    key: UUID
    setup: ProfileData


class Edit(Create, Version):
    action: Literal["edit"]


class SavePlan(Version):
    key: UUID
    action: Literal["plan"]
    plan: Budget


class Change(Version):
    key: UUID
    action: Literal["duplicate", "archive", "restore", "delete", "select"]


class Receipt(Version):
    id: UUID
