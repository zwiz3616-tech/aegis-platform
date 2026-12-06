import uuid
from datetime import date

from pydantic import BaseModel


class ExecutiveOverview(BaseModel):
    period_start: date
    period_end: date
    total_revenue: float
    total_expense: float
    profit: float
    margin_pct: float | None
    budget_planned: float
    budget_actual: float
    budget_variance_pct: float | None
    open_risks: int
    outstanding_approvals: int
    open_incidents: int
    is_demo_data: bool


class ExecutiveBriefing(BaseModel):
    type: str = "ai_generated_interpretation"
    summary: str
    source_refs: list[str]
    generated_at: str
