import uuid
from datetime import date

from sqlalchemy import ForeignKey, Numeric, Date
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import UUIDPKMixin, TimestampMixin, TenantScopedMixin


class FinancialRecord(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "financial_records"

    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True
    )
    category: Mapped[str]  # "revenue" | "expense"
    amount: Mapped[float] = mapped_column(Numeric(14, 2))
    currency: Mapped[str] = mapped_column(default="USD")
    record_date: Mapped[date] = mapped_column(Date)
    source: Mapped[str] = mapped_column(default="manual")
    is_demo_data: Mapped[bool] = mapped_column(default=False)


class Budget(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "budgets"

    department_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("departments.id"), nullable=True
    )
    period_start: Mapped[date] = mapped_column(Date)
    period_end: Mapped[date] = mapped_column(Date)
    category: Mapped[str]
    planned_amount: Mapped[float] = mapped_column(Numeric(14, 2))
