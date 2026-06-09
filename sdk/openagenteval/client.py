"""OpenAgentEval Python SDK — typed, async-capable HTTP client."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator

import httpx

DEFAULT_BASE_URL = "http://localhost:8000"


class OpenAgentEvalClient:
    """Synchronous client. Use `AsyncOpenAgentEvalClient` for async code."""

    def __init__(self, api_key: str, base_url: str = DEFAULT_BASE_URL, timeout: float = 60.0) -> None:
        self._http = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
        )

    # --- Datasets ---

    def create_dataset(self, name: str, description: str = "", tags: list[str] | None = None) -> dict[str, Any]:
        return self._post("/api/v1/datasets", {"name": name, "description": description, "tags": tags or []})

    def list_datasets(self, tag: str | None = None) -> list[dict[str, Any]]:
        params = {"tag": tag} if tag else {}
        return self._get("/api/v1/datasets", params=params)

    def upload_dataset(self, dataset_id: str, items: list[dict[str, Any]], description: str = "") -> dict[str, Any]:
        return self._post(
            f"/api/v1/datasets/{dataset_id}/versions",
            {"items": items, "version_description": description},
        )

    def import_jsonl(self, dataset_id: str, path: str | Path) -> dict[str, Any]:
        with open(path, "rb") as f:
            resp = self._http.post(
                f"/api/v1/datasets/{dataset_id}/import",
                files={"file": (Path(path).name, f, "application/x-ndjson")},
            )
        resp.raise_for_status()
        return resp.json()

    def export_jsonl(self, dataset_id: str, version_id: str, path: str | Path) -> None:
        resp = self._http.get(f"/api/v1/datasets/{dataset_id}/versions/{version_id}/export")
        resp.raise_for_status()
        Path(path).write_bytes(resp.content)

    # --- Experiments & Runs ---

    def create_experiment(self, name: str, description: str = "") -> dict[str, Any]:
        return self._post("/api/v1/experiments", {"name": name, "description": description})

    def run_evaluation(
        self,
        experiment_id: str,
        name: str,
        provider: str,
        model: str,
        evaluators: list[str],
        items: list[dict[str, Any]] | None = None,
        dataset_id: str | None = None,
        dataset_version_id: str | None = None,
        config: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "name": name,
            "provider": provider,
            "model": model,
            "evaluators": evaluators,
            "config": config or {},
        }
        if items:
            payload["items"] = items
        if dataset_id:
            payload["dataset_id"] = dataset_id
        if dataset_version_id:
            payload["dataset_version_id"] = dataset_version_id
        return self._post(f"/api/v1/experiments/{experiment_id}/runs", payload)

    def get_run(self, experiment_id: str, run_id: str) -> dict[str, Any]:
        return self._get(f"/api/v1/experiments/{experiment_id}/runs/{run_id}")

    def wait_for_run(self, experiment_id: str, run_id: str, poll_interval: float = 2.0) -> dict[str, Any]:
        import time
        while True:
            run = self.get_run(experiment_id, run_id)
            if run["status"] in ("completed", "failed", "cancelled"):
                return run
            time.sleep(poll_interval)

    def list_results(self, experiment_id: str, run_id: str, limit: int = 100) -> list[dict[str, Any]]:
        return self._get(f"/api/v1/experiments/{experiment_id}/runs/{run_id}/results", params={"limit": limit})

    def leaderboard(self, experiment_id: str) -> list[dict[str, Any]]:
        return self._get(f"/api/v1/experiments/{experiment_id}/leaderboard")

    # --- Prompts ---

    def create_prompt(self, name: str, messages: list[dict[str, Any]], description: str = "") -> dict[str, Any]:
        return self._post("/api/v1/prompts", {"name": name, "description": description, "messages": messages})

    def list_prompts(self) -> list[dict[str, Any]]:
        return self._get("/api/v1/prompts")

    # --- Providers / Evaluators ---

    def list_providers(self) -> dict[str, Any]:
        return self._get("/api/v1/providers")

    # --- HTTP helpers ---

    def _get(self, path: str, params: dict | None = None) -> Any:
        resp = self._http.get(path, params=params)
        resp.raise_for_status()
        return resp.json()

    def _post(self, path: str, body: dict) -> Any:
        resp = self._http.post(path, json=body)
        resp.raise_for_status()
        return resp.json()

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> "OpenAgentEvalClient":
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()


class AsyncOpenAgentEvalClient:
    """Async client for use with asyncio / FastAPI / etc."""

    def __init__(self, api_key: str, base_url: str = DEFAULT_BASE_URL, timeout: float = 60.0) -> None:
        self._http = httpx.AsyncClient(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=timeout,
        )

    async def create_dataset(self, name: str, description: str = "", tags: list[str] | None = None) -> dict[str, Any]:
        return await self._post("/api/v1/datasets", {"name": name, "description": description, "tags": tags or []})

    async def run_evaluation(self, experiment_id: str, **kwargs: Any) -> dict[str, Any]:
        payload = {"name": kwargs.get("name", "run"), **kwargs}
        return await self._post(f"/api/v1/experiments/{experiment_id}/runs", payload)

    async def _get(self, path: str, params: dict | None = None) -> Any:
        resp = await self._http.get(path, params=params)
        resp.raise_for_status()
        return resp.json()

    async def _post(self, path: str, body: dict) -> Any:
        resp = await self._http.post(path, json=body)
        resp.raise_for_status()
        return resp.json()

    async def aclose(self) -> None:
        await self._http.aclose()

    async def __aenter__(self) -> "AsyncOpenAgentEvalClient":
        return self

    async def __aexit__(self, *_: Any) -> None:
        await self.aclose()
