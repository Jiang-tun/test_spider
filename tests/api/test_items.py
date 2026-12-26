"""Items 接口集成测试（分页 CRUD + 过滤）."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_item_crud_roundtrip(client: TestClient) -> None:
    """创建 -> 查询 -> 更新 -> 删除 -> 404 全链路."""
    # 创建（非生产环境认证占位自动通过）
    resp = client.post(
        "/api/v1/items",
        json={"title": "hello", "description": "world", "price": 9.9},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["title"] == "hello"
    assert body["trace_id"]
    item_id = body["data"]["id"]

    # 列表（分页）
    resp = client.get("/api/v1/items")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["total"] >= 1
    assert any(it["id"] == item_id for it in data["content"])

    # 过滤
    resp = client.get("/api/v1/items", params={"title": "hel"})
    assert resp.status_code == 200
    assert all("hel" in it["title"] for it in resp.json()["data"]["content"])

    # 详情
    resp = client.get(f"/api/v1/items/{item_id}")
    assert resp.status_code == 200
    assert resp.json()["data"]["id"] == item_id

    # 更新
    resp = client.patch(f"/api/v1/items/{item_id}", json={"title": "updated"})
    assert resp.status_code == 200
    assert resp.json()["data"]["title"] == "updated"
    assert resp.json()["data"]["description"] == "world"  # 未传字段不受影响

    # 删除
    resp = client.delete(f"/api/v1/items/{item_id}")
    assert resp.status_code == 200

    # 再次查询 404
    resp = client.get(f"/api/v1/items/{item_id}")
    assert resp.status_code == 404
    assert resp.json()["code"] == 40400


def test_get_missing_item_returns_404(client: TestClient) -> None:
    """查询不存在的 Item 返回统一 404 结构."""
    resp = client.get("/api/v1/items/999999")
    assert resp.status_code == 404
    body = resp.json()
    assert body["code"] == 40400
    assert body["message"] == "资源不存在"
