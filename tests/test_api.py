"""
API tests for the SWAYAM Handbook Assistant.

The handbook is fixed and auto-indexed on startup (see conftest.py for the
tiny 2-page test PDF used here), so there is no upload flow to test --
these exercise health, query, citation, and metrics behaviour instead.
"""


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["handbook_indexed"] is True
    assert body["chunks_indexed"] >= 1


def test_root_serves_chat_ui(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_query_returns_answer_with_page_citations(client):
    response = client.post(
        "/query", json={"question": "How many days of annual leave are offered?"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["answer"]
    assert body["sources"], "expected at least one page citation"
    for source in body["sources"]:
        assert "page_number" in source
        assert "snippet" in source
        assert isinstance(source["page_number"], int)
    assert body["retrieval"]["chunks_used"] >= 1


def test_query_rejects_empty_question(client):
    response = client.post("/query", json={"question": "   "})
    assert response.status_code == 422


def test_metrics_endpoint_reflects_indexed_handbook(client):
    response = client.get("/metrics")
    assert response.status_code == 200
    body = response.json()
    assert body["documents_indexed"] == 1
    assert body["chunks_indexed"] >= 1
