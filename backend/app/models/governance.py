import uuid

from sqlalchemy import ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import UUIDPKMixin, TimestampMixin, TenantScopedMixin


class ModelUsage(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "model_usage"

    provider: Mapped[str]
    model: Mapped[str]
    request_type: Mapped[str]  # chat|embedding|agent|workflow
    input_tokens: Mapped[int] = mapped_column(default=0)
    output_tokens: Mapped[int] = mapped_column(default=0)
    latency_ms: Mapped[int] = mapped_column(default=0)
    estimated_cost_usd: Mapped[float | None] = mapped_column(nullable=True)
    status: Mapped[str] = mapped_column(default="success")


class EvaluationRecord(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "evaluation_records"

    agent_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("agents.id"), nullable=True)
    name: Mapped[str]
    input: Mapped[str]
    expected: Mapped[str] = mapped_column(default="")
    actual: Mapped[str] = mapped_column(default="")
    score: Mapped[float | None] = mapped_column(nullable=True)
