from __future__ import annotations

import re
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.auth import CurrentUser
from app.db.engine import get_db
from app.models.prompt import Prompt, PromptVersion
from app.schemas.prompt import PromptCreate, PromptResponse, PromptVersionCreate, PromptVersionResponse

router = APIRouter(prefix="/prompts", tags=["prompts"])
DB = Annotated[AsyncSession, Depends(get_db)]

_VAR_RE = re.compile(r"\{\{(\w+)\}\}")


def _extract_variables(messages: list[dict]) -> list[str]:
    variables: set[str] = set()
    for msg in messages:
        content = msg.get("content", "")
        if isinstance(content, str):
            variables.update(_VAR_RE.findall(content))
    return sorted(variables)


@router.post("", response_model=PromptResponse, status_code=status.HTTP_201_CREATED)
async def create_prompt(payload: PromptCreate, current_user: CurrentUser, db: DB) -> PromptResponse:
    prompt = Prompt(
        owner_id=current_user.id,
        name=payload.name,
        description=payload.description,
        tags=payload.tags,
        is_public=payload.is_public,
        current_version=1,
    )
    db.add(prompt)
    await db.flush()

    messages_dicts = [m.model_dump() for m in payload.messages]
    version = PromptVersion(
        prompt_id=prompt.id,
        version=1,
        messages=messages_dicts,
        variables=_extract_variables(messages_dicts),
        prompt_config=payload.prompt_config,
        commit_message=payload.commit_message or "Initial version",
    )
    db.add(version)
    return PromptResponse.model_validate(prompt)


@router.get("", response_model=list[PromptResponse])
async def list_prompts(
    current_user: CurrentUser,
    db: DB,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, le=200),
) -> list[PromptResponse]:
    prompts = (await db.scalars(
        select(Prompt)
        .where((Prompt.owner_id == current_user.id) | (Prompt.is_public == True))
        .order_by(Prompt.updated_at.desc())
        .offset(skip).limit(limit)
    )).all()
    return [PromptResponse.model_validate(p) for p in prompts]


@router.get("/{prompt_id}", response_model=PromptResponse)
async def get_prompt(prompt_id: uuid.UUID, current_user: CurrentUser, db: DB) -> PromptResponse:
    prompt = await _get_prompt_or_404(prompt_id, current_user.id, db)
    return PromptResponse.model_validate(prompt)


@router.delete("/{prompt_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_prompt(prompt_id: uuid.UUID, current_user: CurrentUser, db: DB) -> None:
    prompt = await _get_prompt_or_404(prompt_id, current_user.id, db)
    await db.delete(prompt)


@router.post("/{prompt_id}/versions", response_model=PromptVersionResponse, status_code=status.HTTP_201_CREATED)
async def create_version(
    prompt_id: uuid.UUID,
    payload: PromptVersionCreate,
    current_user: CurrentUser,
    db: DB,
) -> PromptVersionResponse:
    prompt = await _get_prompt_or_404(prompt_id, current_user.id, db)
    new_version = prompt.current_version + 1
    prompt.current_version = new_version

    messages_dicts = [m.model_dump() for m in payload.messages]
    version = PromptVersion(
        prompt_id=prompt_id,
        version=new_version,
        messages=messages_dicts,
        variables=_extract_variables(messages_dicts),
        prompt_config=payload.prompt_config,
        commit_message=payload.commit_message,
    )
    db.add(version)
    await db.flush()
    return PromptVersionResponse.model_validate(version)


@router.get("/{prompt_id}/versions", response_model=list[PromptVersionResponse])
async def list_versions(prompt_id: uuid.UUID, current_user: CurrentUser, db: DB) -> list[PromptVersionResponse]:
    await _get_prompt_or_404(prompt_id, current_user.id, db)
    versions = (await db.scalars(
        select(PromptVersion).where(PromptVersion.prompt_id == prompt_id).order_by(PromptVersion.version.desc())
    )).all()
    return [PromptVersionResponse.model_validate(v) for v in versions]


@router.post("/{prompt_id}/rollback/{version}", response_model=PromptVersionResponse, status_code=status.HTTP_201_CREATED)
async def rollback(prompt_id: uuid.UUID, version: int, current_user: CurrentUser, db: DB) -> PromptVersionResponse:
    """Create a new version that is a copy of the target version (non-destructive rollback)."""
    prompt = await _get_prompt_or_404(prompt_id, current_user.id, db)
    target = (await db.scalars(
        select(PromptVersion).where(PromptVersion.prompt_id == prompt_id, PromptVersion.version == version)
    )).first()
    if not target:
        raise HTTPException(status_code=404, detail=f"Version {version} not found")

    new_version = prompt.current_version + 1
    prompt.current_version = new_version
    v = PromptVersion(
        prompt_id=prompt_id,
        version=new_version,
        messages=target.messages,
        variables=target.variables,
        prompt_config=target.prompt_config,
        commit_message=f"Rollback to v{version}",
    )
    db.add(v)
    await db.flush()
    return PromptVersionResponse.model_validate(v)


async def _get_prompt_or_404(prompt_id: uuid.UUID, user_id: uuid.UUID, db: AsyncSession) -> Prompt:
    prompt = await db.get(Prompt, prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    if prompt.owner_id != user_id and not prompt.is_public:
        raise HTTPException(status_code=403, detail="Access denied")
    return prompt
