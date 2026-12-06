import uuid

from pydantic import BaseModel


class CollectionCreate(BaseModel):
    name: str
    access_role_min: str = "employee"


class CollectionOut(CollectionCreate):
    id: uuid.UUID

    class Config:
        from_attributes = True


class DocumentOut(BaseModel):
    id: uuid.UUID
    collection_id: uuid.UUID | None
    filename: str
    mime_type: str
    size_bytes: int
    status: str
    error: str | None

    class Config:
        from_attributes = True


class SearchRequest(BaseModel):
    query: str
    collection_ids: list[uuid.UUID] | None = None
    limit: int = 5


class SearchResultItem(BaseModel):
    document_id: uuid.UUID
    chunk_id: uuid.UUID
    content: str
    score: float
