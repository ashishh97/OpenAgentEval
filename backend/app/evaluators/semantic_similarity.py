from __future__ import annotations

from typing import Any

import numpy as np

from app.evaluators.base import BaseEvaluator, EvaluatorResult, register


@register
class SemanticSimilarityEvaluator(BaseEvaluator):
    name = "semantic_similarity"
    description = "Cosine similarity between sentence embeddings of actual vs expected output."

    _model: Any = None  # lazy-loaded sentence transformer

    def __init__(self, threshold: float = 0.8, model_name: str = "all-MiniLM-L6-v2", **_: Any) -> None:
        self.threshold = threshold
        self.model_name = model_name

    def _get_model(self) -> Any:
        if SemanticSimilarityEvaluator._model is None:
            from sentence_transformers import SentenceTransformer
            SemanticSimilarityEvaluator._model = SentenceTransformer(self.model_name)
        return SemanticSimilarityEvaluator._model

    async def evaluate(
        self,
        input: dict[str, Any],
        actual_output: dict[str, Any],
        expected_output: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
    ) -> EvaluatorResult:
        if expected_output is None:
            return EvaluatorResult(score=0.0, passed=False, reasoning="No expected output provided.")

        actual_text = actual_output.get("text", actual_output.get("content", str(actual_output)))
        expected_text = expected_output.get("text", expected_output.get("content", str(expected_output)))

        model = self._get_model()
        embeddings = model.encode([actual_text, expected_text], convert_to_numpy=True)
        a, b = embeddings[0], embeddings[1]
        similarity = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-10))
        # Clamp to [0, 1]
        score = max(0.0, min(1.0, similarity))
        passed = score >= self.threshold

        return EvaluatorResult(
            score=score,
            passed=passed,
            reasoning=f"Cosine similarity: {score:.4f} (threshold: {self.threshold})",
        )

    def get_config_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "threshold": {"type": "number", "minimum": 0, "maximum": 1, "default": 0.8},
                "model_name": {"type": "string", "default": "all-MiniLM-L6-v2"},
            },
        }
