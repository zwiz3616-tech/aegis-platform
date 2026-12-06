from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, AsyncIterator


@dataclass
class ToolDefinition:
    name: str
    description: str
    input_schema: dict[str, Any]


@dataclass
class ToolUseRequest:
    id: str
    name: str
    input: dict[str, Any]


@dataclass
class CompletionResult:
    text: str
    tool_uses: list[ToolUseRequest] = field(default_factory=list)
    stop_reason: str = "end_turn"
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0


class AIProvider(ABC):
    """Provider abstraction so a future OpenAI/Gemini adapter only needs to
    implement this interface. See SYSTEM_ARCHITECTURE.md §1/API ARCHITECTURE."""

    name: str

    @abstractmethod
    async def complete(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[ToolDefinition] | None = None,
        max_tokens: int = 2048,
    ) -> CompletionResult: ...

    @abstractmethod
    async def stream(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[ToolDefinition] | None = None,
        max_tokens: int = 2048,
    ) -> AsyncIterator[str]: ...
