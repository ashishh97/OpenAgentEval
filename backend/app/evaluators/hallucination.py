from __future__ import annotations

import json
from typing import Any

from app.evaluators.base import BaseEvaluator, EvaluatorResult, register

_SYSTEM = "You are an expert fact-checker. Identify hallucinations in AI responses."

_TEMPLATE = """## Task
Determine if the AI's response contains hallucinations relative to the provided context.

**Context / Source Documents:**
{context}

**User Query:**
{input}

**AI Response:**
{actual_output}

## Instructions
A hallucination is any claim in the response that is not supported by or contradicts the context.

Return JSON:
- "score": float in [0.0, 1.0] where 1.0 = no hallucinations, 0.0 = severe hallucinations
- "passed": boolean (true if score >= threshold)
- "hallucinated_claims": list of strings identifying hallucinated statements
- "reasoning": short explanation

Respond with JSON only."""


@register
class HallucinationEvaluator(BaseEvaluator):
    name = "hallucination"
    description = "Detects claims in the output not supported by provided context (faithfulness)."

    def __init__(
        self,
        threshold: float = 0.8,
        judge_model: str = "gpt-4o-mini",
        judge_provider: str = "openai",
        **_: Any,
    ) -> None:
        self.threshold = threshold
        self.judge_model = judge_model
        self.judge_provider = judge_provider

    async def evaluate(
        self,
        input: dict[str, Any],
        actual_output: dict[str, Any],
        expected_output: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
    ) -> EvaluatorResult:
        ctx_text = json.dumps(context or {}, ensure_ascii=False)
        input_text = json.dumps(input, ensure_ascii=False)
        actual_text = json.dumps(actual_output, ensure_ascii=False)

        prompt = _TEMPLATE.format(
            context=ctx_text, input=input_text, actual_output=actual_text
        )

        raw = await self._call_judge(prompt)

        try:
            data = json.loads(raw)
            score = max(0.0, min(1.0, float(data.get("score", 0.0))))
            passed = bool(data.get("passed", score >= self.threshold))
            reasoning = str(data.get("reasoning", ""))
            hallucinated = data.get("hallucinated_claims", [])
        except (json.JSONDecodeError, ValueError):
            score, passed, reasoning, hallucinated = 0.0, False, f"Parse error: {raw[:200]}", []

        return EvaluatorResult(
            score=score,
            passed=passed,
            reasoning=reasoning,
            metadata={"hallucinated_claims": hallucinated},
        )

    async def _call_judge(self, prompt: str) -> str:
        if self.judge_provider == "openai":
            from openai import AsyncOpenAI
            client = AsyncOpenAI()
            response = await client.chat.completions.create(
                model=self.judge_model,
                messages=[{"role": "system", "content": _SYSTEM}, {"role": "user", "content": prompt}],
                temperature=0.0,
                response_format={"type": "json_object"},
            )
            return response.choices[0].message.content or "{}"
        raise ValueError(f"Unsupported judge_provider: {self.judge_provider!r}")

    def get_config_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "threshold": {"type": "number", "minimum": 0, "maximum": 1, "default": 0.8},
                "judge_model": {"type": "string", "default": "gpt-4o-mini"},
            },
        }
