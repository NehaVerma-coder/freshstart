"""Tests for GET /health, security headers, CORS, and body limits."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import MAX_REQUEST_BYTES


def test_health_returns_envelope_and_headers(client: TestClient) -> None:
    resp = client.get("/health", headers={"Origin": "http://localhost:3000"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["success"] is True
    assert body["error"] is None
    assert body["data"]["status"] == "up"
    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert resp.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_blocks_unlisted_origin(client: TestClient) -> None:
    resp = client.get("/health", headers={"Origin": "https://evil.example"})
    assert resp.status_code == 200
    assert "access-control-allow-origin" not in resp.headers


def test_oversized_request_rejected_with_413(client: TestClient) -> None:
    resp = client.post("/health", content=b"x" * (MAX_REQUEST_BYTES + 1))
    assert resp.status_code == 413
    body = resp.json()
    assert body["success"] is False
    assert "5 MB" in body["error"]
