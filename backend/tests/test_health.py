import pytest
from app.config import get_settings
from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError


@pytest.fixture
def client() -> TestClient:
    get_settings.cache_clear()
    with TestClient(create_app()) as test_client:
        yield test_client
    get_settings.cache_clear()


def test_live(client: TestClient) -> None:
    response = client.get("/api/v1/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "live"}


def test_ready(client: TestClient) -> None:
    try:
        response = client.get("/api/v1/health/ready")
    except OperationalError:
        pytest.fail("Postgres is not reachable. Start it before running this test.")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}
