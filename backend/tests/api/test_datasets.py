import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_dataset(auth_client: AsyncClient):
    resp = await auth_client.post("/api/v1/datasets", json={
        "name": "My Test Dataset",
        "description": "For unit tests",
        "tags": ["test", "unit"],
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "My Test Dataset"
    assert data["tags"] == ["test", "unit"]
    return data["id"]


@pytest.mark.asyncio
async def test_list_datasets(auth_client: AsyncClient):
    await auth_client.post("/api/v1/datasets", json={"name": "Dataset A"})
    await auth_client.post("/api/v1/datasets", json={"name": "Dataset B"})
    resp = await auth_client.get("/api/v1/datasets")
    assert resp.status_code == 200
    assert len(resp.json()) >= 2


@pytest.mark.asyncio
async def test_create_version_and_items(auth_client: AsyncClient):
    ds_resp = await auth_client.post("/api/v1/datasets", json={"name": "Versioned"})
    ds_id = ds_resp.json()["id"]

    items = [{"input": {"query": f"question {i}"}, "expected_output": {"text": f"answer {i}"}} for i in range(5)]
    resp = await auth_client.post(f"/api/v1/datasets/{ds_id}/versions", json={"items": items})
    assert resp.status_code == 201
    assert resp.json()["item_count"] == 5

    version_id = resp.json()["id"]
    items_resp = await auth_client.get(f"/api/v1/datasets/{ds_id}/versions/{version_id}/items")
    assert items_resp.status_code == 200
    assert len(items_resp.json()) == 5


@pytest.mark.asyncio
async def test_delete_dataset(auth_client: AsyncClient):
    ds_resp = await auth_client.post("/api/v1/datasets", json={"name": "To Delete"})
    ds_id = ds_resp.json()["id"]
    del_resp = await auth_client.delete(f"/api/v1/datasets/{ds_id}")
    assert del_resp.status_code == 204
    get_resp = await auth_client.get(f"/api/v1/datasets/{ds_id}")
    assert get_resp.status_code == 404
