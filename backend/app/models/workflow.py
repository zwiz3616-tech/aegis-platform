import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, JSON, DateTime, Boolean
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import UUIDPKMixin, TimestampMixin, TenantScopedMixin


class Workflow(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "workflows"

    name: Mapped[str]
    status: Mapped[str] = mapped_column(default="draft")  # draft|active|disabled
    created_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))


class WorkflowVersion(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "workflow_versions"

    workflow_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workflows.id"), index=True)
    version: Mapped[int]
    definition: Mapped[dict] = mapped_column(JSON)  # {nodes: [...], edges: [...]}
    is_current: Mapped[bool] = mapped_column(Boolean, default=True)


class WorkflowExecution(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "workflow_executions"

    workflow_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workflows.id"), index=True)
    workflow_version_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workflow_versions.id"))
    triggered_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(default="running")  # running|paused|succeeded|failed
    current_step_id: Mapped[str | None] = mapped_column(nullable=True)
    steps: Mapped[list] = mapped_column(JSON, default=list)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ApprovalRequest(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "approval_requests"

    type: Mapped[str]  # workflow_step|agent_action|report
    target_type: Mapped[str]
    target_id: Mapped[str]
    requested_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(default="pending")  # pending|approved|rejected
    decided_by: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reason: Mapped[str | None] = mapped_column(nullable=True)
