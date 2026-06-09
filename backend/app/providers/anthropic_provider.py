from __future__ import annotations

import time
from typing import Any

from app.providers.base import BaseProvider, Message, ProviderResponse, register_provider

_PRICING: dict[str, tuple[float, float]] = {
    "claude-opus-4": (0.015, 0.075),
    "claude-sonnet-4": (0.003, 0.015),
    "claude-haiku-4": (0.00025, 0.00125),
    "claude-3-5-sonnet": (0.003, 0.015),
    "claude-3-5-haiku": (0.0008, 0.004),
    "claude-3-opus": (0.015, 0.075),
}


@register_provider
class AnthropicProvider(BaseProvider):
    name = "anthropic"

    async def complete(
        self,
        messages: list[Message],
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> ProviderResponse:
        import anthropic

        client = anthropic.AsyncAnthropic(api_key=self.api_key)

        system_content = ""
        anthropic_messages = []
        for m in messages:
            if m.role == "system":
                system_content = m.content if isinstance(m.content, str) else str(m.content)
            else:
                anthropic_messages.append({"role": m.role, "content": m.content})

        anthropic_tools = None
        if tools:
            anthropic_tools = [
                {
                    "name": t["function"]["name"],
                    "description": t["function"].get("description", ""),
                    "input_schema": t["function"].get("parameters", {"type": "object", "properties": {}}),
                }
                for t in tools
                if t.get("type") == "function"
            ]

        start = time.perf_counter()
        response = await client.messages.create(
            model=self.model,
            system=system_content or anthropic.NOT_GIVEN,
            messages=anthropic_messages,
            tools=anthropic_tools or anthropic.NOT_GIVEN,
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        latency_ms = (time.perf_counter() - start) * 1000

        content = ""
        tool_calls = []
        for block in response.content:
            if block.type == "text":
                content = block.text
            elif block.type == "tool_use":
                tool_calls.append({
                    "id": block.id,
                    "type": "function",
                    "function": {"name": block.name, "arguments": str(block.input)},
                })

        prompt_tokens = response.usage.input_tokens
        completion_tokens = response.usage.output_tokens

        return ProviderResponse(
            content=content,
            tool_calls=tool_calls,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            cost_usd=self.calculate_cost(prompt_tokens, completion_tokens),
            latency_ms=latency_ms,
            model=response.model,
            raw={"id": response.id, "stop_reason": response.stop_reason},
        )

    def cost_per_token(self) -> tuple[float, float]:
        for key, pricing in _PRICING.items():
            if self.model.startswith(key):
                return pricing
        return (0.003, 0.015)
