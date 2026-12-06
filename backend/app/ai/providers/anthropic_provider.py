import time
from typing import Any, AsyncIterator

import anthropic

from app.ai.providers.base import AIProvider, CompletionResult, ToolDefinition, ToolUseRequest
from app.core.config import settings


class AnthropicProvider(AIProvider):
    name = "anthropic"

    def __init__(self, api_key: str | None = None, model: str | None = None):
        self.api_key = api_key or settings.anthropic_api_key
        self.model = model or settings.anthropic_model
        self._client: anthropic.AsyncAnthropic | None = None

    def _require_client(self) -> anthropic.AsyncAnthropic:
        if not self.api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not configured on the server. "
                "Set it in backend/.env — never in frontend code."
            )
        if self._client is None:
            self._client = anthropic.AsyncAnthropic(api_key=self.api_key)
        return self._client

    @staticmethod
    def _to_anthropic_tools(tools: list[ToolDefinition] | None) -> list[dict[str, Any]] | None:
        if not tools:
            return None
        return [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in tools]

    async def complete(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[ToolDefinition] | None = None,
        max_tokens: int = 2048,
    ) -> CompletionResult:
        client = self._require_client()
        start = time.monotonic()
        response = await client.messages.create(
            model=self.model,
            system=system,
            messages=messages,
            tools=self._to_anthropic_tools(tools) or anthropic.NOT_GIVEN,
            max_tokens=max_tokens,
        )
        latency_ms = int((time.monotonic() - start) * 1000)

        text_parts: list[str] = []
        tool_uses: list[ToolUseRequest] = []
        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)
            elif block.type == "tool_use":
                tool_uses.append(ToolUseRequest(id=block.id, name=block.name, input=block.input))

        return CompletionResult(
            text="".join(text_parts),
            tool_uses=tool_uses,
            stop_reason=response.stop_reason or "end_turn",
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            latency_ms=latency_ms,
        )

    async def stream(
        self,
        system: str,
        messages: list[dict[str, Any]],
        tools: list[ToolDefinition] | None = None,
        max_tokens: int = 2048,
    ) -> AsyncIterator[str]:
        client = self._require_client()
        async with client.messages.stream(
            model=self.model,
            system=system,
            messages=messages,
            tools=self._to_anthropic_tools(tools) or anthropic.NOT_GIVEN,
            max_tokens=max_tokens,
        ) as stream:
            async for text in stream.text_stream:
                yield text
