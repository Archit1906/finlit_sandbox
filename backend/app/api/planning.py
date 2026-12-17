"""Read-only projections of a fictional opening snapshot and editable plan."""
from fastapi import APIRouter

from app.engines.planning import summarize
from app.schemas.planning import Plan, Summary

router = APIRouter()


@router.post("/planning/summary", tags=["planning"])
def planning_summary(plan: Plan) -> Summary:
    return summarize(plan)
