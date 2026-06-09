from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.auth import CurrentUser
from app.db.engine import get_db
from app.models.dataset import DatasetItem, DatasetVersion
from app.models.experiment import Experiment, EvaluationResult, EvaluationRun
from app.schemas.experiment import (
    EvaluationResultResponse,
    EvaluationRunCreate,
    EvaluationRunResponse,
    ExperimentCreate,
    ExperimentResponse,
    LeaderboardEntry,
)
from app.services.evaluation_service import EvaluationService

router = APIRouter(prefix="/experiments", tags=["experiments"])
DB = Annotated[AsyncSession, Depends(get_db)]


@router.post("", response_model=ExperimentResponse, status_code=status.HTTP_201_CREATED)
async def create_experiment(payload: ExperimentCreate, current_user: CurrentUser, db: DB) -> ExperimentResponse:
    experiment = Experiment(owner_id=current_user.id, **payload.model_dump())
    db.add(experiment)
    await db.flush()
    r = ExperimentResponse.model_validate(experiment)
    r.run_count = 0
    return r


@router.get("", response_model=list[ExperimentResponse])
async def list_experiments(
    current_user: CurrentUser,
    db: DB,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, le=200),
) -> list[ExperimentResponse]:
    experiments = (await db.scalars(
        select(Experiment)
        .where(Experiment.owner_id == current_user.id)
        .order_by(Experiment.created_at.desc())
        .offset(skip).limit(limit)
    )).all()
    result = []
    for e in experiments:
        r = ExperimentResponse.model_validate(e)
        r.run_count = await db.scalar(select(func.count()).where(EvaluationRun.experiment_id == e.id)) or 0
        result.append(r)
    return result


@router.get("/{experiment_id}", response_model=ExperimentResponse)
async def get_experiment(experiment_id: uuid.UUID, current_user: CurrentUser, db: DB) -> ExperimentResponse:
    exp = await _get_experiment_or_404(experiment_id, current_user.id, db)
    r = ExperimentResponse.model_validate(exp)
    r.run_count = await db.scalar(select(func.count()).where(EvaluationRun.experiment_id == experiment_id)) or 0
    return r


@router.delete("/{experiment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_experiment(experiment_id: uuid.UUID, current_user: CurrentUser, db: DB) -> None:
    exp = await _get_experiment_or_404(experiment_id, current_user.id, db)
    await db.delete(exp)


# --- Runs ---

@router.post("/{experiment_id}/runs", response_model=EvaluationRunResponse, status_code=status.HTTP_201_CREATED)
async def create_run(
    experiment_id: uuid.UUID,
    payload: EvaluationRunCreate,
    current_user: CurrentUser,
    db: DB,
) -> EvaluationRunResponse:
    await _get_experiment_or_404(experiment_id, current_user.id, db)

    service = EvaluationService(db)
    run = await service.create_run(
        experiment_id=experiment_id,
        name=payload.name,
        provider=payload.provider,
        model=payload.model,
        evaluators=payload.evaluators,
        dataset_id=payload.dataset_id,
        dataset_version_id=payload.dataset_version_id,
        prompt_id=payload.prompt_id,
        prompt_version_id=payload.prompt_version_id,
        config=payload.config,
    )
    await db.flush()

    # Collect items
    items: list[dict] = []
    if payload.items:
        items = payload.items
    elif payload.dataset_version_id:
        db_items = (await db.scalars(
            select(DatasetItem)
            .where(DatasetItem.version_id == payload.dataset_version_id)
            .order_by(DatasetItem.index)
        )).all()
        items = [{"input": i.input, "expected_output": i.expected_output, "dataset_item_id": str(i.id)} for i in db_items]

    await db.commit()

    # Dispatch to Celery
    if items:
        from app.workers.tasks import run_evaluation_task
        task = run_evaluation_task.delay(
            run_id=str(run.id),
            items=items,
            api_key=payload.config.get("api_key"),
        )
        from sqlalchemy import update
        await db.execute(
            update(EvaluationRun).where(EvaluationRun.id == run.id).values(celery_task_id=task.id)
        )
        await db.commit()

    return EvaluationRunResponse.model_validate(run)


@router.get("/{experiment_id}/runs", response_model=list[EvaluationRunResponse])
async def list_runs(
    experiment_id: uuid.UUID,
    current_user: CurrentUser,
    db: DB,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, le=200),
) -> list[EvaluationRunResponse]:
    await _get_experiment_or_404(experiment_id, current_user.id, db)
    runs = (await db.scalars(
        select(EvaluationRun)
        .where(EvaluationRun.experiment_id == experiment_id)
        .order_by(EvaluationRun.created_at.desc())
        .offset(skip).limit(limit)
    )).all()
    return [EvaluationRunResponse.model_validate(r) for r in runs]


@router.get("/{experiment_id}/runs/{run_id}", response_model=EvaluationRunResponse)
async def get_run(experiment_id: uuid.UUID, run_id: uuid.UUID, current_user: CurrentUser, db: DB) -> EvaluationRunResponse:
    await _get_experiment_or_404(experiment_id, current_user.id, db)
    run = await db.get(EvaluationRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Evaluation run not found")
    return EvaluationRunResponse.model_validate(run)


@router.get("/{experiment_id}/runs/{run_id}/results", response_model=list[EvaluationResultResponse])
async def list_results(
    experiment_id: uuid.UUID,
    run_id: uuid.UUID,
    current_user: CurrentUser,
    db: DB,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, le=1000),
    status_filter: str | None = Query(None, alias="status"),
) -> list[EvaluationResultResponse]:
    await _get_experiment_or_404(experiment_id, current_user.id, db)
    q = (
        select(EvaluationResult)
        .where(EvaluationResult.run_id == run_id)
        .options(selectinload(EvaluationResult.scores))
        .order_by(EvaluationResult.index)
        .offset(skip).limit(limit)
    )
    if status_filter:
        q = q.where(EvaluationResult.status == status_filter)
    results = (await db.scalars(q)).all()
    return [EvaluationResultResponse.model_validate(r) for r in results]


@router.get("/{experiment_id}/leaderboard", response_model=list[LeaderboardEntry])
async def leaderboard(experiment_id: uuid.UUID, current_user: CurrentUser, db: DB) -> list[LeaderboardEntry]:
    await _get_experiment_or_404(experiment_id, current_user.id, db)
    runs = (await db.scalars(
        select(EvaluationRun)
        .where(EvaluationRun.experiment_id == experiment_id, EvaluationRun.status == "completed")
        .order_by(EvaluationRun.created_at.desc())
    )).all()
    return [
        LeaderboardEntry(
            run_id=r.id,
            run_name=r.name,
            model=r.model,
            provider=r.provider,
            created_at=r.created_at,
            scores=r.aggregate_scores,
            total_cost_usd=r.total_cost_usd,
            avg_latency_ms=r.avg_latency_ms,
        )
        for r in runs
    ]


async def _get_experiment_or_404(exp_id: uuid.UUID, user_id: uuid.UUID, db: AsyncSession) -> Experiment:
    exp = await db.get(Experiment, exp_id)
    if not exp:
        raise HTTPException(status_code=404, detail="Experiment not found")
    if exp.owner_id != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return exp
