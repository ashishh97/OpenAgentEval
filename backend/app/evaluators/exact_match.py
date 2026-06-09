from typing import Any

from app.evaluators.base import BaseEvaluator, EvaluatorResult, register


@register
class ExactMatchEvaluator(BaseEvaluator):
    name = "exact_match"
    description = "Checks if the actual output exactly matches the expected output string."

    def __init__(self, case_sensitive: bool = True, strip_whitespace: bool = True, **_: Any) -> None:
        self.case_sensitive = case_sensitive
        self.strip_whitespace = strip_whitespace

    async def evaluate(
        self,
        input: dict[str, Any],
        actual_output: dict[str, Any],
        expected_output: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
    ) -> EvaluatorResult:
        if expected_output is None:
            return EvaluatorResult(score=0.0, passed=False, reasoning="No expected output provided.")

        actual = actual_output.get("text", actual_output.get("content", str(actual_output)))
        expected = expected_output.get("text", expected_output.get("content", str(expected_output)))

        if self.strip_whitespace:
            actual = actual.strip()
            expected = expected.strip()

        if not self.case_sensitive:
            actual = actual.lower()
            expected = expected.lower()

        passed = actual == expected
        return EvaluatorResult(
            score=1.0 if passed else 0.0,
            passed=passed,
            reasoning=f"Exact match {'succeeded' if passed else 'failed'}.",
        )

    def get_config_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "case_sensitive": {"type": "boolean", "default": True},
                "strip_whitespace": {"type": "boolean", "default": True},
            },
        }
