import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class DatasetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    extra_data: dict[str, Any] = Field(default_factory=dict)
    is_public: bool = False


class DatasetUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=255)
    description: str | None = None
    tags: list[str] | None = None
    extra_data: dict[str, Any] | None = None
    is_public: bool | None = None


class DatasetResponse(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    description: str | None
    tags: list[str]
    extra_data: dict[str, Any]
    is_public: bool
    created_at: datetime
    updated_at: datetime
    version_count: int = 0

    model_config = {"from_attributes": True}


class DatasetVersionResponse(BaseModel):
    id: uuid.UUID
    dataset_id: uuid.UUID
    version: int
    description: str | None
    item_count: int
    schema: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetItemCreate(BaseModel):
    input: dict[str, Any]
    expected_output: dict[str, Any] | None = None
    extra_data: dict[str, Any] = Field(default_factory=dict)


class DatasetItemResponse(BaseModel):
    id: uuid.UUID
    version_id: uuid.UUID
    index: int
    input: dict[str, Any]
    expected_output: dict[str, Any] | None
    extra_data: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class DatasetImportRequest(BaseModel):
    """JSONL import: list of items."""
    items: list[DatasetItemCreate]
    version_description: str | None = None
