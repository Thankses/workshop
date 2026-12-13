from app.main import create_app
from fastapi.testclient import TestClient


def test_openapi_lists_health() -> None:
    schema = create_app().openapi()
    paths = schema["paths"]
    assert "/api/v1/health/live" in paths
    assert "/api/v1/health/ready" in paths


def test_unknown_route_uses_error_envelope() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/api/v1/missing")
    body = response.json()
    assert response.status_code == 404
    assert body["error"]["code"] == "not_found"
    assert body["error"]["request_id"]
    assert response.headers["x-request-id"] == body["error"]["request_id"]
