from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class Health(BaseModel):
    status: Literal["ok"] = "ok"


@router.get("/health", response_model=Health, tags=["operations"])
def health() -> Health:
    """Process liveness. Storage availability is independent."""
    return Health()
