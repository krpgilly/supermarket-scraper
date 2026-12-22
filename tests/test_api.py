from fastapi.testclient import TestClient
from api.app import app


def test_summary():
    r = TestClient(app).get("/summary")
    assert r.status_code == 200
    assert "summary" in r.json()
