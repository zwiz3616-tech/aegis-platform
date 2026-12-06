import uuid
from datetime import datetime

from pydantic import BaseModel


class WorkflowCreate(BaseModel):
    name: str
    definition: dict  # {"nodes": [...], "edges": [...]}


class WorkflowOut(BaseModel):
    id: uuid.UUID
    name: str
    status: str

    class Config:
        from_attributes = True


class WorkflowDetailOut(WorkflowOut):
    definition: dict
    version: int


class WorkflowExecuteRequest(BaseModel):
    input_context: dict = {}


class WorkflowExecutionOut(BaseModel):
    id: uuid.UUID
    workflow_id: uuid.UUID
    status: str
    current_step_id: str | None
    steps: list
    started_at: datetime
    finished_at: datetime | None

    class Config:
        from_attributes = True


class ApprovalDecisionRequest(BaseModel):
    decision: str  # approve|reject
    reason: str | None = None


class ApprovalOut(BaseModel):
    id: uuid.UUID
    type: str
    target_type: str
    target_id: str
    status: str
    reason: str | None

    class Config:
        from_attributes = True
