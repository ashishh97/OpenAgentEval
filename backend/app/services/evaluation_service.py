from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.logging import get_logger
from app.evaluators import get_evaluator
from app.models.dataset import DatasetItem, DatasetVersion
from app.models.experiment import EvaluationResult, EvaluationRun, MetricScore
from app.providers import get_provider
from app.providers.base import Message

log = get_logger(__name__)


class EvaluationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_run(
        self,
        experiment_id: uuid.UUID,
        name: str,
        provider: str,
        model: str,
        evaluators: list[str],
        dataset_id: uuid.UUID | None = None,
        dataset_version_id: uuid.UUID | None = None,
        prompt_id: uuid.UUID | None = None,
        prompt_version_id: uuid.UUID | None = None,
        config: dict[str, Any] | None = None,
    ) -> EvaluationRun:
        run = EvaluationRun(
            experiment_id=experiment_id,
            name=name,
            provider=provider,
            model=model,
            evaluators=evaluators,
            dataset_id=dataset_id,
            dataset_version_id=dataset_version_id,
            prompt_id=prompt_id,
            prompt_version_id=prompt_version_id,
            config=config or {},
            status="pending",
        )
        self.db.add(run)
        await self.db.flush()
        return run

    async def run_evaluation(
        self,
        run_id: uuid.UUID,
        items: list[dict[str, Any]],
        api_key: str | None = None,
    ) -> None:
        """Execute evaluation synchronously. Called from Celery worker."""
        run = await self.db.get(EvaluationRun, run_id)
        if not run:
            log.error("evaluation_run_not_found", run_id=str(run_id))
            return

        await self.db.execute(
            update(EvaluationRun)
            .where(EvaluationRun.id == run_id)
            .values(status="running", started_at=datetime.now(UTC), total_items=len(items))
        )
        await self.db.commit()

        provider = get_provider(run.provider, run.model, api_key=api_key)
        evaluator_config = run.config.get("evaluator_config", {})

        semaphore = asyncio.Semaphore(10)

        async def process_item(idx: int, item: dict[str, Any]) -> None:
            async with semaphore:
                await self._process_single_item(run, provider, evaluator_config, idx, item)

        tasks = [process_item(i, item) for i, item in enumerate(items)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        failed = sum(1 for r in results if isinstance(r, Exception))
        completed = len(items) - failed

        # Compute aggregate scores
        agg = await self._compute_aggregate_scores(run_id)

        total_cost = sum(
            r.cost_usd
            for r in (await self.db.scalars(
                select(EvaluationResult).where(EvaluationResult.run_id == run_id)
            )).all()
        )

        await self.db.execute(
            update(EvaluationRun)
            .where(EvaluationRun.id == run_id)
            .values(
                status="completed",
                completed_at=datetime.now(UTC),
                completed_items=completed,
                failed_items=failed,
                total_cost_usd=total_cost,
                aggregate_scores=agg,
            )
        )
        await self.db.commit()
        log.info("evaluation_run_completed", run_id=str(run_id), completed=completed, failed=failed)

    async def _process_single_item(
        self,
        run: EvaluationRun,
        provider: Any,
        evaluator_config: dict[str, Any],
        idx: int,
        item: dict[str, Any],
    ) -> None:
        input_data = item.get("input", item)
        expected = item.get("expected_output")
        context = item.get("context")

        result = EvaluationResult(
            run_id=run.id,
            dataset_item_id=item.get("dataset_item_id"),
            index=idx,
            input=input_data,
            expected_output=expected,
            status="running",
        )
        self.db.add(result)
        await self.db.flush()

        try:
            messages = self._build_messages(input_data, run.config)
            tools = run.config.get("tools")
            response = await provider.complete(
                messages=messages,
                tools=tools,
                temperature=run.config.get("temperature", 0.0),
                max_tokens=run.config.get("max_tokens", 4096),
            )

            actual_output = {"text": response.content, "tool_calls": response.tool_calls}
            result.actual_output = actual_output
            result.trace = [{"role": "assistant", "content": response.content}]
            result.tool_calls = response.tool_calls
            result.latency_ms = response.latency_ms
            result.prompt_tokens = response.prompt_tokens
            result.completion_tokens = response.completion_tokens
            result.cost_usd = response.cost_usd
            result.status = "completed"

            for evaluator_name in run.evaluators:
                cfg = evaluator_config.get(evaluator_name, {})
                try:
                    evaluator = get_evaluator(evaluator_name, cfg)
                    eval_result = await evaluator.evaluate(input_data, actual_output, expected, context)
                    score = MetricScore(
                        result_id=result.id,
                        evaluator=evaluator_name,
                        score=eval_result.score,
                        extra_data={
                            "passed": eval_result.passed,
                            "reasoning": eval_result.reasoning,
                            **eval_result.metadata,
                        },
                    )
                    self.db.add(score)
                except Exception as e:
                    log.warning("evaluator_failed", evaluator=evaluator_name, error=str(e))

        except Exception as e:
            result.status = "failed"
            result.error_message = str(e)
            log.error("item_evaluation_failed", idx=idx, error=str(e))

        await self.db.flush()

    def _build_messages(self, input_data: dict[str, Any], config: dict[str, Any]) -> list[Message]:
        if "messages" in input_data:
            return [Message(role=m["role"], content=m["content"]) for m in input_data["messages"]]
        system = config.get("system_prompt", "You are a helpful assistant.")
        user_text = input_data.get("text", input_data.get("query", input_data.get("input", str(input_data))))
        return [
            Message(role="system", content=system),
            Message(role="user", content=user_text),
        ]

    async def _compute_aggregate_scores(self, run_id: uuid.UUID) -> dict[str, float]:
        results = (await self.db.scalars(
            select(EvaluationResult)
            .where(EvaluationResult.run_id == run_id)
            .options(selectinload(EvaluationResult.scores))
        )).all()

        aggregates: dict[str, list[float]] = {}
        for result in results:
            for score in result.scores:
                aggregates.setdefault(score.evaluator, []).append(score.score)

        return {
            evaluator: sum(scores) / len(scores)
            for evaluator, scores in aggregates.items()
            if scores
        }
