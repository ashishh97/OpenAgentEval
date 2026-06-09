from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ProviderResponse:
    content: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    model: str = ""
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class Message:
    role: str  # system | user | assistant | tool
    content: str | list[dict[str, Any]]
    tool_call_id: str | None = None
    name: str | None = None


class BaseProvider(ABC):
    name: str

    def __init__(self, model: str, api_key: str | None = None, **kwargs: Any) -> None:
        self.model = model
        self.api_key = api_key
        self.extra = kwargs

    @abstractmethod
    async def complete(
        self,
        messages: list[Message],
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        **kwargs: Any,
    ) -> ProviderResponse:
        ...

    @abstractmethod
    def cost_per_token(self) -> tuple[float, float]:
        """Return (prompt_cost_per_1k, completion_cost_per_1k) in USD."""
        ...

    def calculate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        p, c = self.cost_per_token()
        return (prompt_tokens * p + completion_tokens * c) / 1000


_REGISTRY: dict[str, type[BaseProvider]] = {}


def register_provider(cls: type[BaseProvider]) -> type[BaseProvider]:
    _REGISTRY[cls.name] = cls
    return cls


def get_provider(name: str, model: str, api_key: str | None = None, **kwargs: Any) -> BaseProvider:
    if name not in _REGISTRY:
        raise ValueError(f"Unknown provider: {name!r}. Available: {list(_REGISTRY)}")
    return _REGISTRY[name](model=model, api_key=api_key, **kwargs)


def list_providers() -> list[str]:
    return list(_REGISTRY.keys())
