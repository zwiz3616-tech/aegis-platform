import uuid

from pydantic import BaseModel


class AgentCreate(BaseModel):
    name: str
    purpose: str = ""
    system_instructions: str = ""
    provider: str = "anthropic"
    model: str = "claude-sonnet-5-5"
    max_steps: int = 8
    max_duration_seconds: int = 60
    tool_codes: list[str] = []
    collection_ids: list[uuid.UUID] = []


class AgentOut(BaseModel):
    id: uuid.UUID
    name: str
    purpose: str
    system_instructions: str
    provider: str
    model: str
    max_steps: int
    max_duration_seconds: int
    status: str

    class Config:
        from_attributes = True


class AgentRunRequest(BaseModel):
    input: str


class AgentExecutionOut(BaseModel):
    id: uuid.UUID
    agent_id: uuid.UUID
    input: str
    steps: list
    tool_calls: list
    duration_ms: int
    result: str | None
    error: str | None
    approval_status: str

    class Config:
        from_attributes = True
