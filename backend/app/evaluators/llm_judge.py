from __future__ import annotations

import json
from typing import Any

from app.evaluators.base import BaseEvaluator, EvaluatorResult, register

_DEFAULT_SYSTEM = """You are an expert evaluator assessing AI model outputs.
Score the response on the given criteria and return JSON only."""

_DEFAULT_TEMPLATE = """## Task
Evaluate the following AI response.

**Input:** {input}
**Expected Output:** {expected_output}
**Actual Output:** {actual_output}

## Criteria
{criteria}

## Instructions
Return a JSON object with:
- "score": float between 0.0 and 1.0
- "passed": boolean (true if score >= threshold)
- "reasoning": short explanation (2-3 sentences)

Respond with JSON only, no markdown fences."""


@register
class LLMJudgeEvaluator(BaseEvaluator):
    name = "llm_judge"
    description = "Uses an LLM to score outputs against custom criteria (requires API key)."

    def __init__(
        self,
        criteria: str = "Accuracy, relevance, and completeness.",
        threshold: float = 0.7,
        judge_model: str = "gpt-4o-mini",
        judge_provider: str = "openai",
        system_prompt: str = _DEFAULT_SYSTEM,
        prompt_template: str = _DEFAULT_TEMPLATE,
        **_: Any,
    ) -> None:
        self.criteria = criteria
        self.threshold = threshold
        self.judge_model = judge_model
        self.judge_provider = judge_provider
        self.system_prompt = system_prompt
        self.prompt_template = prompt_template

    async def evaluate(
        self,
        input: dict[str, Any],
        actual_output: dict[str, Any],
        expected_output: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
    ) -> EvaluatorResult:
        prompt = self.prompt_template.format(
            input=json.dumps(input, ensure_ascii=False),
            expected_output=json.dumps(expected_output, ensure_ascii=False) if expected_output else "N/A",
            actual_output=json.dumps(actual_output, ensure_ascii=False),
            criteria=self.criteria,
        )

        raw = await self._call_judge(prompt)

        try:
            data = json.loads(raw)
            score = float(data.get("score", 0.0))
            score = max(0.0, min(1.0, score))
            passed = bool(data.get("passed", score >= self.threshold))
            reasoning = str(data.get("reasoning", ""))
        except (json.JSONDecodeError, KeyError, ValueError):
            score = 0.0
            passed = False
            reasoning = f"Failed to parse judge response: {raw[:200]}"

        return EvaluatorResult(
            score=score,
            passed=passed,
            reasoning=reasoning,
            metadata={"judge_model": self.judge_model, "raw_response": raw[:500]},
        )

    async def _call_judge(self, prompt: str) -> str:
        if self.judge_provider == "openai":
            return await self._call_openai(prompt)
        if self.judge_provider == "anthropic":
            return await self._call_anthropic(prompt)
        raise ValueError(f"Unsupported judge_provider: {self.judge_provider!r}")

    async def _call_openai(self, prompt: str) -> str:
        from openai import AsyncOpenAI
        client = AsyncOpenAI()
        response = await client.chat.completions.create(
            model=self.judge_model,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": prompt},
            ],
            temperature=0.0,
            response_format={"type": "json_object"},
        )
        return response.choices[0].message.content or "{}"

    async def _call_anthropic(self, prompt: str) -> str:
        import anthropic
        client = anthropic.AsyncAnthropic()
        message = await client.messages.create(
            model=self.judge_model,
            max_tokens=512,
            system=self.system_prompt,
            messages=[{"role": "user", "content": prompt}],
        )
        return message.content[0].text

    def get_config_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "criteria": {"type": "string"},
                "threshold": {"type": "number", "minimum": 0, "maximum": 1, "default": 0.7},
                "judge_model": {"type": "string", "default": "gpt-4o-mini"},
                "judge_provider": {"type": "string", "enum": ["openai", "anthropic"], "default": "openai"},
            },
        }
