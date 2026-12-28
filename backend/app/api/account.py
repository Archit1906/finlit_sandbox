from datetime import datetime
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Request, Response
from pydantic import Field, model_validator

from app.schemas.planning import Amount, Input
from app.schemas.profiles import Difficulty, GoalChoice, Persona, Risk
from app.services import access

router = APIRouter(prefix="/account", tags=["account"])


class Claim(Input):
    domain: Literal["life", "practice", "learning"]


class Select(Input):
    context: UUID


class SignOut(Input):
    everywhere: bool = Field(strict=True)


class Draft(Input):
    name: str = Field(min_length=1, max_length=40, pattern=r"\S")
    mode: Literal["Financial life"]
    persona: Persona
    income: Amount
    savings: Amount
    expenses: Amount
    debt: Amount
    age: str = Field(pattern=r"^([1-9][0-9]{0,2})?$")
    dependents: str = Field(pattern=r"^([0-9]{1,2})?$")
    risk: Risk
    difficulty: Difficulty | None = None  # Historical metadata only
    goals: list[GoalChoice] = Field(min_length=1, max_length=6)

    @model_validator(mode="after")
    def validate_persona(self):
        custom = self.persona == "Custom profile"
        if (bool(self.age) != custom or bool(self.dependents) != custom
                or len(set(self.goals)) != len(self.goals)):
            raise ValueError("Invalid profile")
        return self


class BrowserIdentity(Input):
    session_id: UUID | None
    expires_at: datetime | None
    contexts: dict[str, str]


@router.get("/identity")
def browser_identity(request: Request) -> BrowserIdentity:
    return access.browser_identity(request)


@router.get("/me")
def account(request: Request):
    return access.summary(request)


@router.post("/claim")
def claim(request: Request, command: Claim):
    with access.authorized(request) as (db, actor):
        return dict(id=access.claim(db, actor, command.domain, request.cookies))


@router.post("/select")
def select(request: Request, command: Select):
    return dict(id=access.select_workspace(request, command.context))


@router.post("/draft")
def draft(request: Request, command: Draft):
    return dict(id=access.copy_draft(request, command.model_dump_json()))


@router.post("/logout")
def logout(request: Request, response: Response, command: SignOut):
    access.logout(request, command.everywhere)
    response.delete_cookie(access.cookie_name(request), secure=request.app.state.secure,
                           httponly=True, samesite="lax")
    return dict(signed_out=True)
