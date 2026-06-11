from __future__ import annotations

import io
import json
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.auth import CurrentUser
from app.db.engine import get_db
from app.models.dataset import Dataset, DatasetItem, DatasetVersion
from app.schemas.dataset import (
    DatasetCreate,
    DatasetImportRequest,
    DatasetItemCreate,
    DatasetItemResponse,
    DatasetResponse,
    DatasetUpdate,
    DatasetVersionResponse,
)

router = APIRouter(prefix="/datasets", tags=["datasets"])

DB = Annotated[AsyncSession, Depends(get_db)]


@router.post("", response_model=DatasetResponse, status_code=status.HTTP_201_CREATED)
async def create_dataset(payload: DatasetCreate, current_user: CurrentUser, db: DB) -> DatasetResponse:
    dataset = Dataset(owner_id=current_user.id, **payload.model_dump())
    db.add(dataset)
    await db.flush()
    response = DatasetResponse.model_validate(dataset)
    response.version_count = 0
    return response


@router.get("", response_model=list[DatasetResponse])
async def list_datasets(
    current_user: CurrentUser,
    db: DB,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, le=200),
    tag: str | None = None,
) -> list[DatasetResponse]:
    q = select(Dataset).where(
        (Dataset.owner_id == current_user.id) | (Dataset.is_public == True)
    )
    if tag:
        q = q.where(Dataset.tags.contains([tag]))
    q = q.offset(skip).limit(limit).order_by(Dataset.created_at.desc())
    datasets = (await db.scalars(q)).all()

    responses = []
    for d in datasets:
        r = DatasetResponse.model_validate(d)
        count = await db.scalar(select(func.count()).where(DatasetVersion.dataset_id == d.id))
        r.version_count = count or 0
        responses.append(r)
    return responses


@router.get("/{dataset_id}", response_model=DatasetResponse)
async def get_dataset(dataset_id: uuid.UUID, current_user: CurrentUser, db: DB) -> DatasetResponse:
    dataset = await _get_dataset_or_404(dataset_id, current_user.id, db)
    r = DatasetResponse.model_validate(dataset)
    r.version_count = await db.scalar(select(func.count()).where(DatasetVersion.dataset_id == dataset_id)) or 0
    return r


@router.patch("/{dataset_id}", response_model=DatasetResponse)
async def update_dataset(
    dataset_id: uuid.UUID, payload: DatasetUpdate, current_user: CurrentUser, db: DB
) -> DatasetResponse:
    dataset = await _get_dataset_or_404(dataset_id, current_user.id, db)
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(dataset, field, value)
    await db.flush()
    return DatasetResponse.model_validate(dataset)


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(dataset_id: uuid.UUID, current_user: CurrentUser, db: DB) -> None:
    dataset = await _get_dataset_or_404(dataset_id, current_user.id, db)
    await db.delete(dataset)


# --- Versions ---

@router.post("/{dataset_id}/versions", response_model=DatasetVersionResponse, status_code=status.HTTP_201_CREATED)
async def create_version(
    dataset_id: uuid.UUID,
    payload: DatasetImportRequest,
    current_user: CurrentUser,
    db: DB,
) -> DatasetVersionResponse:
    dataset = await _get_dataset_or_404(dataset_id, current_user.id, db)
    latest_version = await db.scalar(
        select(func.max(DatasetVersion.version)).where(DatasetVersion.dataset_id == dataset_id)
    ) or 0

    version = DatasetVersion(
        dataset_id=dataset_id,
        version=latest_version + 1,
        description=payload.version_description,
        item_count=len(payload.items),
    )
    db.add(version)
    await db.flush()

    for idx, item in enumerate(payload.items):
        db.add(DatasetItem(version_id=version.id, index=idx, **item.model_dump()))

    return DatasetVersionResponse.model_validate(version)


@router.get("/{dataset_id}/versions", response_model=list[DatasetVersionResponse])
async def list_versions(dataset_id: uuid.UUID, current_user: CurrentUser, db: DB) -> list[DatasetVersionResponse]:
    await _get_dataset_or_404(dataset_id, current_user.id, db)
    versions = (await db.scalars(
        select(DatasetVersion).where(DatasetVersion.dataset_id == dataset_id).order_by(DatasetVersion.version)
    )).all()
    return [DatasetVersionResponse.model_validate(v) for v in versions]


@router.get("/{dataset_id}/versions/{version_id}/items", response_model=list[DatasetItemResponse])
async def list_items(
    dataset_id: uuid.UUID,
    version_id: uuid.UUID,
    current_user: CurrentUser,
    db: DB,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, le=1000),
) -> list[DatasetItemResponse]:
    await _get_dataset_or_404(dataset_id, current_user.id, db)
    items = (await db.scalars(
        select(DatasetItem)
        .where(DatasetItem.version_id == version_id)
        .order_by(DatasetItem.index)
        .offset(skip)
        .limit(limit)
    )).all()
    return [DatasetItemResponse.model_validate(i) for i in items]


@router.post("/{dataset_id}/import", response_model=DatasetVersionResponse, status_code=status.HTTP_201_CREATED)
async def import_jsonl(
    dataset_id: uuid.UUID,
    file: UploadFile,
    current_user: CurrentUser,
    db: DB,
) -> DatasetVersionResponse:
    """Import items from a JSONL file (one JSON object per line)."""
    await _get_dataset_or_404(dataset_id, current_user.id, db)
    content = await file.read()
    items = []
    for line in content.decode().splitlines():
        line = line.strip()
        if line:
            try:
                obj = json.loads(line)
                items.append(DatasetItemCreate(
                    input=obj.get("input", obj),
                    expected_output=obj.get("expected_output"),
                    extra_data=obj.get("metadata", {}),
                ))
            except json.JSONDecodeError:
                continue

    payload = DatasetImportRequest(items=items, version_description=f"Imported from {file.filename}")
    return await create_version(dataset_id, payload, current_user, db)


@router.get("/{dataset_id}/versions/{version_id}/export")
async def export_jsonl(dataset_id: uuid.UUID, version_id: uuid.UUID, current_user: CurrentUser, db: DB) -> StreamingResponse:
    """Export a dataset version as JSONL."""
    await _get_dataset_or_404(dataset_id, current_user.id, db)
    items = (await db.scalars(
        select(DatasetItem).where(DatasetItem.version_id == version_id).order_by(DatasetItem.index)
    )).all()

    def generate():
        for item in items:
            yield json.dumps({
                "input": item.input,
                "expected_output": item.expected_output,
                "metadata": item.extra_data,
            }) + "\n"

    return StreamingResponse(
        generate(),
        media_type="application/x-ndjson",
        headers={"Content-Disposition": f"attachment; filename=dataset_{version_id}.jsonl"},
    )


async def _get_dataset_or_404(dataset_id: uuid.UUID, user_id: uuid.UUID, db: AsyncSession) -> Dataset:
    dataset = await db.get(Dataset, dataset_id)
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    if dataset.owner_id != user_id and not dataset.is_public:
        raise HTTPException(status_code=403, detail="Access denied")
    return dataset
