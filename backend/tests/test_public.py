from datetime import datetime

import pytest
from app.config import get_settings
from app.main import create_app
from app.catalog.format import early_is_open, hero_lines, weekday_label
from fastapi.testclient import TestClient


@pytest.fixture
def client() -> TestClient:
    get_settings.cache_clear()
    with TestClient(create_app()) as test_client:
        yield test_client
    get_settings.cache_clear()


def test_14_december_2026_is_monday_on_the_workshop_clock() -> None:
    moment = datetime.fromisoformat("2026-12-14T10:00:00+05:30")
    assert weekday_label(moment, "Asia/Kolkata") == "Mon, 14 Dec"


def test_early_bird_is_closed_after_10_december() -> None:
    ends = datetime.fromisoformat("2026-12-10T23:59:59+05:30")
    assert early_is_open(ends, datetime.fromisoformat("2026-12-10T18:00:00+05:30"))
    assert not early_is_open(ends, datetime.fromisoformat("2026-12-12T10:00:00+05:30"))


def test_seeded_workshop_uses_the_real_weekday(client: TestClient) -> None:
    response = client.get("/api/v1/workshops/claude-workshop")
    assert response.status_code == 200
    body = response.json()
    assert body["when"]["day"] == "Mon, 14 Dec"
    assert body["early_open"] is False
    assert body["host"]["thanks_label"] == "0 Thankses"
    assert body["prices"]["standard"] == "₹249"
    missing = client.get("/api/v1/workshops/not-a-workshop")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"


def test_seed_title_keeps_the_prototype_line_breaks() -> None:
    hero = hero_lines("Master Claude.ai, Claude Code & Claude Ship")
    assert hero["landing_lines"] == ["Claude.ai,", "Claude Code &", "Claude Ship"]
    assert hero["register"] == "seed"
