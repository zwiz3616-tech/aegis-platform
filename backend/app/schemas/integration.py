import uuid

from pydantic import BaseModel


class IntegrationCreate(BaseModel):
    name: str
    provider: str
    auth_type: str = "none"
    config: dict = {}


class IntegrationOut(BaseModel):
    id: uuid.UUID
    name: str
    provider: str
    auth_type: str
    status: str
    last_synced_at: str | None

    class Config:
        from_attributes = True
