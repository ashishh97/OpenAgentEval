import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class PromptMessage(BaseModel):
    role: str  # system | user | assistant
    content: str


class PromptCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    tags: list[str] = Field(default_factory=list)
    is_public: bool = False
    # Initial version
    messages: list[PromptMessage]
    model_config_: dict[str, Any] = Field(default_factory=dict, alias="model_config")
    commit_message: str | None = None


class PromptVersionCreate(BaseModel):
    messages: list[PromptMessage]
    model_config_: dict[str, Any] = Field(default_factory=dict, alias="model_config")
    commit_message: str | None = None


class PromptResponse(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    description: str | None
    tags: list[str]
    is_public: bool
    current_version: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PromptVersionResponse(BaseModel):
    id: uuid.UUID
    prompt_id: uuid.UUID
    version: int
    messages: list[dict[str, Any]]
    variables: list[str]
    model_config_: dict[str, Any]
    commit_message: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
