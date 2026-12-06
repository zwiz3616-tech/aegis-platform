import uuid
from datetime import datetime

from pydantic import BaseModel


class RiskCreate(BaseModel):
    title: str
    category: str = "operational"
    likelihood: int = 1
    impact: int = 1
    owner_id: uuid.UUID | None = None
    mitigation: str = ""


class RiskOut(BaseModel):
    id: uuid.UUID
    title: str
    category: str
    likelihood: int
    impact: int
    score: int
    owner_id: uuid.UUID | None
    status: str
    mitigation: str

    class Config:
        from_attributes = True


class ComplianceTaskCreate(BaseModel):
    title: str
    policy_id: uuid.UUID | None = None
    due_date: datetime | None = None
    assignee_id: uuid.UUID | None = None


class ComplianceTaskOut(ComplianceTaskCreate):
    id: uuid.UUID
    status: str

    class Config:
        from_attributes = True
