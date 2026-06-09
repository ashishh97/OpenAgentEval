from __future__ import annotations

import asyncio
import uuid
from typing import Any

from app.workers.celery_app import celery_app


@celery_app.task(bind=True, name="run_evaluation")
def run_evaluation_task(
    self,
    run_id: str,
    items: list[dict[str, Any]],
    api_key: str | None = None,
) -> dict[str, Any]:
    """Celery task that drives an EvaluationRun to completion."""
    return asyncio.get_event_loop().run_until_complete(
        _async_run_evaluation(self, run_id, items, api_key)
    )


async def _async_run_evaluation(
    task: Any,
    run_id: str,
    items: list[dict[str, Any]],
    api_key: str | None,
) -> dict[str, Any]:
    from app.db.engine import AsyncSessionLocal
    from app.services.evaluation_service import EvaluationService

    async with AsyncSessionLocal() as db:
        service = EvaluationService(db)
        try:
            await service.run_evaluation(
                run_id=uuid.UUID(run_id),
                items=items,
                api_key=api_key,
            )
            return {"status": "completed", "run_id": run_id}
        except Exception as exc:
            from sqlalchemy import update
            from app.models.experiment import EvaluationRun

            await db.execute(
                update(EvaluationRun)
                .where(EvaluationRun.id == uuid.UUID(run_id))
                .values(status="failed", error_message=str(exc))
            )
            await db.commit()
            raise
