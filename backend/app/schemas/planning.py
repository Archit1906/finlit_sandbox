from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Amount = Annotated[str, StringConstraints(strict=True, pattern=r"^[0-9]{1,12}(\.[0-9]{1,2})?$")]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Allocation(Input):
    category: str = Field(min_length=1, max_length=48, pattern=r"\S")
    kind: Literal["Expense", "Transfer"]
    amount: Amount


class Goal(Input):
    name: str = Field(min_length=1, max_length=48, pattern=r"\S")
    target: Amount
    saved: Amount
    deadline: str = Field(pattern=r"^[1-9][0-9]{3}-(0[1-9]|1[0-2])$|^$")


class Plan(Input):
    mode: Literal["Financial life"]
    income: Amount
    savings: Amount
    debt: Amount
    allocations: list[Allocation] = Field(max_length=40)
    goals: list[Goal] = Field(max_length=20)
    example: bool = Field(strict=True)


class Summary(BaseModel):
    net_worth: str
    cash: str
    investments: str
    debt: str
    expenses: str
    transfers: str
    surplus: str
    unallocated: str
    progress: list[str | None]
    assets: dict[str, str]
