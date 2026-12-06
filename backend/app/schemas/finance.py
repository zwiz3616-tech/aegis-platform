import uuid
from datetime import date

from pydantic import BaseModel


class FinancialRecordCreate(BaseModel):
    department_id: uuid.UUID | None = None
    category: str
    amount: float
    currency: str = "USD"
    record_date: date
    source: str = "manual"


class FinancialRecordOut(FinancialRecordCreate):
    id: uuid.UUID
    is_demo_data: bool

    class Config:
        from_attributes = True


class BudgetCreate(BaseModel):
    department_id: uuid.UUID | None = None
    period_start: date
    period_end: date
    category: str
    planned_amount: float


class BudgetOut(BudgetCreate):
    id: uuid.UUID

    class Config:
        from_attributes = True


class VarianceItem(BaseModel):
    category: str
    planned_amount: float
    actual_amount: float
    variance_amount: float
    variance_pct: float | None
