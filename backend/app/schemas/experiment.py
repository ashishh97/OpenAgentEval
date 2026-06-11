import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ExperimentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    extra_data: dict[str, Any] = Field(default_factory=dict)


class ExperimentResponse(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    description: str | None
    tags: list[str]
    extra_data: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    run_count: int = 0

    model_config = {"from_attributes": True}


class EvaluationRunCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    provider: str
    model: str
    evaluators: list[str] = Field(default_factory=list)
    dataset_id: uuid.UUID | None = None
    dataset_version_id: uuid.UUID | None = None
    prompt_id: uuid.UUID | None = None
    prompt_version_id: uuid.UUID | None = None
    config: dict[str, Any] = Field(default_factory=dict)
    # Inline items (alternative to dataset)
    items: list[dict[str, Any]] | None = None


class EvaluationRunResponse(BaseModel):
    id: uuid.UUID
    experiment_id: uuid.UUID
    name: str
    status: str
    provider: str
    model: str
    evaluators: list[str]
    config: dict[str, Any]
    total_items: int
    completed_items: int
    failed_items: int
    total_cost_usd: float
    avg_latency_ms: float | None
    aggregate_scores: dict[str, float]
    error_message: str | None
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    model_config = {"from_attributes": True}


class EvaluationResultResponse(BaseModel):
    id: uuid.UUID
    run_id: uuid.UUID
    index: int
    input: dict[str, Any]
    expected_output: dict[str, Any] | None
    actual_output: dict[str, Any] | None
    trace: list[dict[str, Any]]
    tool_calls: list[dict[str, Any]]
    status: str
    error_message: str | None
    latency_ms: float | None
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    scores: list["MetricScoreResponse"]
    created_at: datetime

    model_config = {"from_attributes": True}


class MetricScoreResponse(BaseModel):
    id: uuid.UUID
    evaluator: str
    score: float
    extra_data: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class LeaderboardEntry(BaseModel):
    run_id: uuid.UUID
    run_name: str
    model: str
    provider: str
    created_at: datetime
    scores: dict[str, float]
    total_cost_usd: float
    avg_latency_ms: float | None
