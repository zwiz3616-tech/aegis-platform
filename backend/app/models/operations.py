import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import UUIDPKMixin, TimestampMixin, TenantScopedMixin


class OperationalKPI(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "operational_kpis"

    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True
    )
    name: Mapped[str]
    target_value: Mapped[float]
    actual_value: Mapped[float]
    unit: Mapped[str] = mapped_column(default="")
    period: Mapped[str] = mapped_column(default="")


class Task(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "tasks"

    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True
    )
    assignee_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    title: Mapped[str]
    status: Mapped[str] = mapped_column(default="open")
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sla_hours: Mapped[int | None] = mapped_column(nullable=True)


class ExceptionRule(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "exception_rules"

    name: Mapped[str]
    metric: Mapped[str]  # references OperationalKPI.name
    operator: Mapped[str]  # "lt" | "gt" | "eq"
    threshold: Mapped[float]
    is_active: Mapped[bool] = mapped_column(default=True)


class Incident(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "incidents"

    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True
    )
    rule_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("exception_rules.id"), nullable=True)
    title: Mapped[str]
    severity: Mapped[str] = mapped_column(default="medium")
    status: Mapped[str] = mapped_column(default="open")
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
