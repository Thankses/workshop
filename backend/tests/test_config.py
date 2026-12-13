from app.config import asyncpg_database_url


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
