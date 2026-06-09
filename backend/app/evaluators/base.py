from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class EvaluatorResult:
    score: float  # always in [0.0, 1.0]
    passed: bool
    reasoning: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


class BaseEvaluator(ABC):
    """All evaluators implement this interface."""

    name: str
    description: str

    @abstractmethod
    async def evaluate(
        self,
        input: dict[str, Any],
        actual_output: dict[str, Any],
        expected_output: dict[str, Any] | None = None,
        context: dict[str, Any] | None = None,
    ) -> EvaluatorResult:
        ...

    def get_config_schema(self) -> dict[str, Any]:
        """Return JSON Schema describing this evaluator's config options."""
        return {}


_REGISTRY: dict[str, type[BaseEvaluator]] = {}


def register(cls: type[BaseEvaluator]) -> type[BaseEvaluator]:
    _REGISTRY[cls.name] = cls
    return cls


def get_evaluator(name: str, config: dict[str, Any] | None = None) -> BaseEvaluator:
    if name not in _REGISTRY:
        raise ValueError(f"Unknown evaluator: {name!r}. Available: {list(_REGISTRY)}")
    cls = _REGISTRY[name]
    return cls(**(config or {}))


def list_evaluators() -> list[dict[str, Any]]:
    return [
        {"name": cls.name, "description": cls.description, "config_schema": cls().get_config_schema()}
        for cls in _REGISTRY.values()
    ]
