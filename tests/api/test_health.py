"""Health 接口测试."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    """健康检查返回应用状态与数据库状态."""
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["database"] in ("up", "down")
    assert "trace_id" not in body or body.get("trace_id") is None
