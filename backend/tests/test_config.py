import pytest
from app.auth.firebase import AuthNotConfiguredError, _certificate
from app.config import Settings, asyncpg_database_url


def test_rewrites_neon_postgres_url() -> None:
    url = asyncpg_database_url(
        "postgresql://user:secret@ep-cool-pooler.us-east-2.aws.neon.tech/neondb"
        "?sslmode=require&channel_binding=require"
    )
    assert url.startswith("postgresql+asyncpg://")
    assert "sslmode" not in url
    assert "channel_binding" not in url
    assert "ssl=require" in url


def test_keeps_asyncpg_url() -> None:
    url = "postgresql+asyncpg://thankses:thankses@postgres:5432/thankses"
    assert asyncpg_database_url(url) == url


def _settings(**kwargs: str) -> Settings:
    values = {
        "database_url": "postgresql+asyncpg://thankses:thankses@localhost/thankses",
        "redis_url": "redis://localhost:6379/0",
        "firebase_service_account_path": "",
        "firebase_service_account_json": "",
    }
    values.update(kwargs)
    return Settings(**values)


def test_firebase_rejects_invalid_json() -> None:
    with pytest.raises(AuthNotConfiguredError):
        _certificate(_settings(firebase_service_account_json="{"))


def test_firebase_rejects_missing_account() -> None:
    with pytest.raises(AuthNotConfiguredError):
        _certificate(_settings())


def test_client_ip_ignores_forwarded_for_until_proxy_is_trusted() -> None:
    from starlette.requests import Request

    from app.net import client_ip

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": "/",
        "raw_path": b"/",
        "query_string": b"",
        "headers": [(b"x-forwarded-for", b"9.9.9.9, 8.8.8.8")],
        "client": ("1.2.3.4", 1234),
        "server": ("test", 80),
    }
    request = Request(scope)
    untrusted = _settings()
    assert untrusted.trust_proxy is False
    assert client_ip(request, untrusted) == "1.2.3.4"
    trusted = _settings(trust_proxy="true")
    assert client_ip(request, trusted) == "9.9.9.9"
