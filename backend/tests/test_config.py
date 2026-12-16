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
    return Settings(
        database_url="postgresql+asyncpg://thankses:thankses@localhost/thankses",
        redis_url="redis://localhost:6379/0",
        firebase_service_account_path="",
        firebase_service_account_json="",
        **kwargs,
    )


def test_firebase_rejects_invalid_json() -> None:
    with pytest.raises(AuthNotConfiguredError):
        _certificate(_settings(firebase_service_account_json="{"))


def test_firebase_rejects_missing_account() -> None:
    with pytest.raises(AuthNotConfiguredError):
        _certificate(_settings())


def test_razorpay_error_message() -> None:
    from app.routers.checkout import razorpay_error_message

    assert razorpay_error_message(None) == ""
    assert razorpay_error_message({"id": "order_1"}) == ""
    assert (
        razorpay_error_message({"error": {"description": "Authentication failed"}})
        == "Authentication failed"
    )
