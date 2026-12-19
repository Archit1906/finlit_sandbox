from uuid import UUID

from fastapi import APIRouter, Request

from app.schemas.profiles import Change, Create, Directory, Edit, History, Receipt, Record, SavePlan
from app.services import profiles

router = APIRouter(prefix="/account/profiles", tags=["financial profiles"])


@router.get("")
def index(request: Request) -> Directory:
    return profiles.read(request)


@router.post("")
def create(request: Request, command: Create) -> Receipt:
    return profiles.mutate(request, command)


@router.get("/{profile}")
def get(request: Request, profile: UUID) -> Record:
    return profiles.read(request, profile)


@router.get("/{profile}/versions")
def versions(request: Request, profile: UUID) -> list[History]:
    return profiles.read(request, profile, history=True)


@router.post("/{profile}")
def change(request: Request, profile: UUID, command: Edit | Change | SavePlan) -> Receipt:
    return profiles.mutate(request, command, profile)
