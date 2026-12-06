import uuid

from sqlalchemy import ARRAY, Float, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.mixins import UUIDPKMixin, TimestampMixin, TenantScopedMixin

EMBEDDING_DIM = 1536

# NOTE: pgvector is not installed on this machine (no official Windows binary;
# building it needs Visual Studio + nmake, and we won't pull an unverified
# third-party binary into the Postgres process). Embeddings are stored as a
# plain float array and cosine similarity is computed in Python instead of
# via pgvector's SQL operator/HNSW index. Correct at this build's scale;
# see DATABASE_DESIGN.md and DEVELOPMENT_STATUS.md for the production note.


class Collection(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "collections"

    name: Mapped[str]
    access_role_min: Mapped[str] = mapped_column(default="employee")


class Document(UUIDPKMixin, TenantScopedMixin, TimestampMixin, Base):
    __tablename__ = "documents"

    collection_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("collections.id"), nullable=True
    )
    uploaded_by: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    filename: Mapped[str]
    mime_type: Mapped[str]
    size_bytes: Mapped[int]
    storage_path: Mapped[str]
    status: Mapped[str] = mapped_column(default="pending")  # pending|processing|ready|failed
    checksum: Mapped[str] = mapped_column(default="")
    error: Mapped[str | None] = mapped_column(nullable=True)


class DocumentChunk(UUIDPKMixin, Base):
    __tablename__ = "document_chunks"

    document_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("documents.id"), index=True)
    chunk_index: Mapped[int]
    content: Mapped[str]
    token_count: Mapped[int] = mapped_column(default=0)
    embedding: Mapped[list[float] | None] = mapped_column(ARRAY(Float), nullable=True)
