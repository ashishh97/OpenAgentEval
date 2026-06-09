from __future__ import annotations

import time
from typing import Any

from app.providers.base import BaseProvider, Message, ProviderResponse, register_provider

# Per-model pricing (prompt/completion per 1k tokens, USD)
_PRICING: dict[str, tuple[float, float]] = {
    "gpt-4o": (0.005, 0.015),
    "gpt-4o-mini": (0.00015, 0.0006),
    "gpt-4-turbo": (0.01, 0.03),
    "gpt-4": (0.03, 0.06),
    "gpt-3.5-turbo": (0.0005, 0.0015),
}


@register_provider
class OpenAIProvider(BaseProvider):
    name = "openai"

    async def complete(
        self,
        messages: list[Message],
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> ProviderResponse:
        from openai import AsyncOpenAI

        client = AsyncOpenAI(api_key=self.api_key)
        oai_messages = [self._to_oai_message(m) for m in messages]

        start = time.perf_counter()
        response = await client.chat.completions.create(
            model=self.model,
            messages=oai_messages,
            tools=tools or None,  # type: ignore[arg-type]
            temperature=temperature,
            max_tokens=max_tokens,
            **kwargs,
        )
        latency_ms = (time.perf_counter() - start) * 1000

        choice = response.choices[0]
        tool_calls = []
        if choice.message.tool_calls:
            tool_calls = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.function.name, "arguments": tc.function.arguments},
                }
                for tc in choice.message.tool_calls
            ]

        usage = response.usage
        prompt_tokens = usage.prompt_tokens if usage else 0
        completion_tokens = usage.completion_tokens if usage else 0

        return ProviderResponse(
            content=choice.message.content or "",
            tool_calls=tool_calls,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            cost_usd=self.calculate_cost(prompt_tokens, completion_tokens),
            latency_ms=latency_ms,
            model=response.model,
            raw=response.model_dump(),
        )

    def cost_per_token(self) -> tuple[float, float]:
        for key, pricing in _PRICING.items():
            if self.model.startswith(key):
                return pricing
        return (0.01, 0.03)  # conservative fallback

    @staticmethod
    def _to_oai_message(m: Message) -> dict[str, Any]:
        msg: dict[str, Any] = {"role": m.role, "content": m.content}
        if m.tool_call_id:
            msg["tool_call_id"] = m.tool_call_id
        if m.name:
            msg["name"] = m.name
        return msg
