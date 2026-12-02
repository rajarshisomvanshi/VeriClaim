def test_health(client):
    body = client.get("/api/v1/health").json()
    assert body["status"] == "ok" and body["version"]


def test_config_exposes_only_safe_values(client):
    body = client.get("/api/v1/config").json()
    assert set(body) == {
        "app_name",
        "version",
        "max_upload_size_mb",
        "max_document_characters",
        "max_answer_characters",
        "accepted_file_types",
    }


def test_examples_endpoint(client):
    body = client.get("/api/v1/examples").json()
    assert len(body) == 3
    assert {"name", "description", "document", "answer", "expected_outcome"} <= set(body[0])


def test_openapi_docs_available(client):
    assert client.get("/api/v1/docs").status_code == 200
    assert "/api/v1/verify" in client.get("/api/v1/openapi.json").json()["paths"]


def test_invalid_request_id_header_is_replaced(client):
    response = client.get("/api/v1/health", headers={"X-Request-ID": "bad id\nwith newline"})
    assert response.headers["X-Request-ID"] != "bad id\nwith newline"
