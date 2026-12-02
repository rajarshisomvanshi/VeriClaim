from tests.helpers import ANSWER, DOC, make_pdf


def test_verify_json_response_structure(client):
    response = client.post("/api/v1/verify", json={"document": DOC, "answer": ANSWER, "document_name": "policy.txt"})
    assert response.status_code == 200
    body = response.json()
    assert body["document_name"] == "policy.txt"
    assert body["total_claims"] == 2
    assert body["summary"] == {"supported": 1, "contradicted": 1, "unsupported": 0, "uncertain": 0}
    for result in body["results"]:
        assert {"claim", "verdict", "confidence", "evidence", "explanation", "similarity", "checks"} <= set(result)


def test_verify_txt_upload(client):
    files = {"file": ("policy.txt", DOC.encode(), "text/plain")}
    response = client.post("/api/v1/verify", data={"answer": ANSWER}, files=files)
    assert response.status_code == 200
    assert response.json()["document_name"] == "policy.txt"
    assert response.json()["summary"]["contradicted"] == 1


def test_verify_pdf_upload(client):
    files = {"file": ("policy.pdf", make_pdf("Digital subscriptions are non-refundable."), "application/pdf")}
    response = client.post("/api/v1/verify", data={"answer": "Digital subscriptions are refundable."}, files=files)
    assert response.status_code == 200, response.text
    assert response.json()["results"][0]["verdict"] == "CONTRADICTED"


def test_invalid_pdf_rejected(client):
    files = {"file": ("broken.pdf", b"not a pdf at all", "application/pdf")}
    response = client.post("/api/v1/verify", data={"answer": ANSWER}, files=files)
    assert response.status_code == 400
    assert "PDF" in response.json()["error"]


def test_unsupported_file_type_rejected(client):
    files = {"file": ("policy.docx", b"data", "application/octet-stream")}
    assert client.post("/api/v1/verify", data={"answer": ANSWER}, files=files).status_code == 415


def test_empty_answer_rejected(client):
    response = client.post("/api/v1/verify", json={"document": DOC, "answer": "   "})
    assert response.status_code == 422
    assert "answer" in response.json()["error"].lower()


def test_empty_document_rejected(client):
    assert client.post("/api/v1/verify", json={"document": "", "answer": ANSWER}).status_code == 422


def test_missing_fields_rejected(client):
    response = client.post("/api/v1/verify", json={"answer": ANSWER})
    assert response.status_code == 422
    assert response.json()["detail"]


def test_oversized_answer_rejected(client):
    assert client.post("/api/v1/verify", json={"document": DOC, "answer": "word " * 10_000}).status_code == 413


def test_wrong_content_type_rejected(client):
    assert client.post("/api/v1/verify", content=b"hello", headers={"content-type": "text/plain"}).status_code == 415
