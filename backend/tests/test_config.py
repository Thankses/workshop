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


def test_admin_slug_is_hmac_hex() -> None:
    from app.admin_url import admin_slug

    assert admin_slug("") == "admin"
    slug = admin_slug("test-secret")
    assert len(slug) == 24
    assert slug == admin_slug("test-secret")
    assert slug != admin_slug("other-secret")
    assert slug.isalnum()


def test_admin_href_uses_settings_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    from app import admin_url
    from app.admin_url import admin_href

    monkeypatch.setattr(
        admin_url,
        "get_settings",
        lambda: _settings(admin_route_secret="test-secret"),
    )
    slug = admin_url.admin_slug("test-secret")
    assert admin_href() == f"/{slug}"
    assert admin_href("workshops", "abc", "edit") == f"/{slug}/workshops/abc/edit"


def test_client_ip_ignores_forwarded_for_until_proxy_is_trusted() -> None:
    from app.net import client_ip
    from starlette.requests import Request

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
