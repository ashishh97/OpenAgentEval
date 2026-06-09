from __future__ import annotations

import time
from typing import Any

from app.providers.base import BaseProvider, Message, ProviderResponse, register_provider

_PRICING: dict[str, tuple[float, float]] = {
    "gemini-1.5-pro": (0.00125, 0.005),
    "gemini-1.5-flash": (0.000075, 0.0003),
    "gemini-2.0-flash": (0.0001, 0.0004),
    "gemini-2.5-pro": (0.00125, 0.01),
}


@register_provider
class GeminiProvider(BaseProvider):
    name = "gemini"

    async def complete(
        self,
        messages: list[Message],
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> ProviderResponse:
        import google.generativeai as genai

        if self.api_key:
            genai.configure(api_key=self.api_key)

        generation_config = genai.GenerationConfig(
            temperature=temperature,
            max_output_tokens=max_tokens,
        )
        model = genai.GenerativeModel(
            model_name=self.model,
            generation_config=generation_config,
        )

        gemini_history = []
        latest_user_prompt = ""
        for m in messages:
            if m.role == "system":
                continue
            content = m.content if isinstance(m.content, str) else str(m.content)
            if m.role == "user":
                latest_user_prompt = content
                gemini_history.append({"role": "user", "parts": [content]})
            elif m.role == "assistant":
                gemini_history.append({"role": "model", "parts": [content]})

        chat = model.start_chat(history=gemini_history[:-1] if gemini_history else [])

        start = time.perf_counter()
        response = await chat.send_message_async(latest_user_prompt or "")
        latency_ms = (time.perf_counter() - start) * 1000

        content = response.text or ""
        prompt_tokens = response.usage_metadata.prompt_token_count if response.usage_metadata else 0
        completion_tokens = response.usage_metadata.candidates_token_count if response.usage_metadata else 0

        return ProviderResponse(
            content=content,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=prompt_tokens + completion_tokens,
            cost_usd=self.calculate_cost(prompt_tokens, completion_tokens),
            latency_ms=latency_ms,
            model=self.model,
        )

    def cost_per_token(self) -> tuple[float, float]:
        for key, pricing in _PRICING.items():
            if self.model.startswith(key):
                return pricing
        return (0.00125, 0.005)
