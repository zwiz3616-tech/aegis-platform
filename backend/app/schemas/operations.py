import uuid
from datetime import datetime

from pydantic import BaseModel


class KPICreate(BaseModel):
    department_id: uuid.UUID | None = None
    name: str
    target_value: float
    actual_value: float
    unit: str = ""
    period: str = ""


class KPIOut(KPICreate):
    id: uuid.UUID

    class Config:
        from_attributes = True


class TaskCreate(BaseModel):
    department_id: uuid.UUID | None = None
    assignee_id: uuid.UUID | None = None
    title: str
    status: str = "open"
    due_date: datetime | None = None
    sla_hours: int | None = None


class TaskOut(TaskCreate):
    id: uuid.UUID

    class Config:
        from_attributes = True


class ExceptionRuleCreate(BaseModel):
    name: str
    metric: str
    operator: str  # lt|gt|eq
    threshold: float
    is_active: bool = True


class ExceptionRuleOut(ExceptionRuleCreate):
    id: uuid.UUID

    class Config:
        from_attributes = True


class IncidentOut(BaseModel):
    id: uuid.UUID
    department_id: uuid.UUID | None
    rule_id: uuid.UUID | None
    title: str
    severity: str
    status: str
    detected_at: datetime
    resolved_at: datetime | None

    class Config:
        from_attributes = True
