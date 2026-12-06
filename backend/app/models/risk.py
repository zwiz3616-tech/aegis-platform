import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import UUIDPKMixin, TimestampMixin, TenantScopedMixin


class Risk(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "risks"

    title: Mapped[str]
    category: Mapped[str] = mapped_column(default="operational")
    likelihood: Mapped[int] = mapped_column(default=1)  # 1-5
    impact: Mapped[int] = mapped_column(default=1)  # 1-5
    score: Mapped[int] = mapped_column(default=1)  # likelihood * impact, computed server-side
    owner_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    status: Mapped[str] = mapped_column(default="open")
    mitigation: Mapped[str] = mapped_column(default="")


class CompliancePolicy(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "policy_documents"

    title: Mapped[str]
    document_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=True)


class ComplianceTask(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "compliance_tasks"

    title: Mapped[str]
    policy_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("policy_documents.id"), nullable=True
    )
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(default="open")
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)


class EvidenceRecord(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "evidence_records"

    compliance_task_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("compliance_tasks.id"))
    document_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("documents.id"), nullable=True)
    note: Mapped[str] = mapped_column(default="")
