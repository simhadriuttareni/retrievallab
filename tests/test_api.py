from fastapi.testclient import TestClient

from retrievallab.main import app


def test_health_and_query():
    client = TestClient(app)
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    r2 = client.post("/query", json={"question": "test question", "mode": "hybrid", "rerank": False})
    assert r2.status_code == 200
    body = r2.json()
    assert "answer" in body and "sources" in body