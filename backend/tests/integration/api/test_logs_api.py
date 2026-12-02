from app.core.config import get_settings
from tests.helpers import ANSWER, DOC


def test_logs_endpoint_traces_a_verification(client):
    response = client.post("/api/v1/verify", json={"document": DOC, "answer": ANSWER}, headers={"X-Request-ID": "trace-test-1"})
    assert response.headers["X-Request-ID"] == "trace-test-1"

    body = client.get("/api/v1/logs", params={"request_id": "trace-test-1"}).json()
    messages = [e["message"] for e in body["entries"]]
    assert body["returned"] == len(body["entries"]) > 0
    assert all(e["request_id"] == "trace-test-1" for e in body["entries"])
    assert any("Claim extraction" in m for m in messages)
    assert any("-> CONTRADICTED" in m and "2 business days" in m for m in messages)
    assert any(m.startswith("Verification finished") for m in messages)
    assert any("candidate #1" in m for m in messages)  # DEBUG detail is buffered


def test_logs_level_and_incremental_filters(client):
    client.post("/api/v1/verify", json={"document": DOC, "answer": " "}, headers={"X-Request-ID": "trace-test-2"})
    warnings = client.get("/api/v1/logs", params={"level": "WARNING", "request_id": "trace-test-2"}).json()["entries"]
    assert warnings and all(e["level"] in ("WARNING", "ERROR", "CRITICAL") for e in warnings)
    last_id = client.get("/api/v1/logs", params={"limit": 1}).json()["entries"][-1]["id"]
    assert all(e["id"] > last_id for e in client.get("/api/v1/logs", params={"after_id": last_id}).json()["entries"])


def test_logs_token_protection(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "logs_api_token", "s3cret")
    assert client.get("/api/v1/logs").status_code == 401
    assert client.get("/api/v1/logs", headers={"X-Logs-Token": "wrong"}).status_code == 401
    assert client.get("/api/v1/logs", headers={"X-Logs-Token": "s3cret"}).status_code == 200


def test_logs_api_can_be_disabled(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "logs_api_enabled", False)
    assert client.get("/api/v1/logs").status_code == 404
