from decimal import Decimal
from fastapi import APIRouter
from pydantic import Field, model_validator

from app.engines.lab import project
from app.schemas.planning import Amount, Input

router = APIRouter()


class Experiment(Input):
    initial: Amount
    monthly: Amount
    target: Amount
    annual: str = Field(pattern=r"^-?[0-9]{1,3}(\.[0-9]{1,2})?$")
    volatility: Amount
    months: int = Field(strict=True, ge=1, le=120)
    expense: Amount
    when: int = Field(strict=True, ge=1, le=120)

    @model_validator(mode="after")
    def limits(self):
        if (self.when > self.months or Decimal(self.target) == 0 or
                not -100 <= Decimal(self.annual) <= 100 or Decimal(self.volatility) > 100):
            raise ValueError("Invalid experiment bounds")
        return self


@router.post("/lab", tags=["intelligence"])
def forecast(plan: Experiment):
    return project(plan)
