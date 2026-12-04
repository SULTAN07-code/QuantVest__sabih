from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_endpoint_reports_scaffold_state():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["stage"] == "foundation-scaffold"
    assert body["database"] == "not_checked"
