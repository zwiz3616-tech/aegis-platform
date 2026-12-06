import uuid
from datetime import datetime

from pydantic import BaseModel


class ModelUsageOut(BaseModel):
    id: uuid.UUID
    provider: str
    model: str
    request_type: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    estimated_cost_usd: float | None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class AuditEventOut(BaseModel):
    id: uuid.UUID
    actor_user_id: uuid.UUID | None
    action: str
    target_type: str
    target_id: str
    metadata_json: dict
    created_at: datetime

    class Config:
        from_attributes = True


class UsageSummary(BaseModel):
    group: str
    request_count: int
    total_input_tokens: int
    total_output_tokens: int
    total_estimated_cost_usd: float | None
