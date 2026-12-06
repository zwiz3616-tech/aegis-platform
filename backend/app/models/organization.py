from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import UUIDPKMixin, TimestampMixin


class Organization(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "organizations"

    name: Mapped[str] = mapped_column(unique=False)
    slug: Mapped[str] = mapped_column(unique=True, index=True)
    plan: Mapped[str] = mapped_column(default="standard")
    is_demo: Mapped[bool] = mapped_column(default=False)
