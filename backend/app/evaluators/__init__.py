# Import all evaluators to trigger their @register decorators
from app.evaluators import (
    exact_match,
    hallucination,
    llm_judge,
    semantic_similarity,
    toxicity,
)
from app.evaluators.base import get_evaluator, list_evaluators

__all__ = ["get_evaluator", "list_evaluators"]
