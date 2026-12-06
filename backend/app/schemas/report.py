import uuid

from pydantic import BaseModel


class ReportTemplateOut(BaseModel):
    id: uuid.UUID
    name: str
    module: str

    class Config:
        from_attributes = True


class ReportCreate(BaseModel):
    template_id: uuid.UUID
    parameters: dict = {}


class ReportOut(BaseModel):
    id: uuid.UUID
    template_id: uuid.UUID
    parameters: dict
    source_refs: list[str]

    class Config:
        from_attributes = True
