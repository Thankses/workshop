from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_ASYNC_PREFIXES: tuple[tuple[str, str], ...] = (
    ("postgresql+asyncpg://", "postgresql+asyncpg://"),
    ("postgres+asyncpg://", "postgresql+asyncpg://"),
    ("postgresql+psycopg://", "postgresql+asyncpg://"),
    ("postgresql+psycopg2://", "postgresql+asyncpg://"),
    ("postgresql://", "postgresql+asyncpg://"),
    ("postgres://", "postgresql+asyncpg://"),
)


def asyncpg_database_url(url: str) -> str:
    raw = url.strip()
    lowered = raw.lower()
    for prefix, replacement in _ASYNC_PREFIXES:
        if lowered.startswith(prefix):
            raw = replacement + raw[len(prefix) :]
            break
    parts = urlsplit(raw)
    query: list[tuple[str, str]] = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        name = key.lower()
        if name == "sslmode":
            query.append(("ssl", value or "require"))
            continue
        if name == "channel_binding":
            continue
        query.append((key, value))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "development"
    debug: bool = False
    database_url: str
    redis_url: str
    public_app_url: str = "http://localhost:3000"
    public_api_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:3000"
    session_cookie_name: str = "thx_session"
    csrf_cookie_name: str = "thx_csrf"
    session_cookie_secure: bool = False
    session_cookie_domain: str = ""
    pass_checkin_jwt_secret: str = ""
    pass_checkin_jwt_issuer: str = "thankses.com"
    revalidate_secret: str = ""
    firebase_service_account_path: str = ""
    firebase_service_account_json: str = ""
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    resend_api_key: str = ""
    resend_webhook_secret: str = ""
    email_from: str = "Thankses <noreply@thankses.com>"
    s3_endpoint_url: str = "http://minio:9000"
    s3_region: str = "ap-south-1"
    s3_access_key_id: str = ""
    s3_secret_access_key: str = ""
    s3_bucket: str = "thankses-media"
    s3_public_base_url: str = ""
    seat_hold_minutes: int = 10
    session_ttl_days: int = 30
    trust_proxy: bool = False
    host_approval_required: bool = False
    apple_sign_in_enabled: bool = False
    admin_email: str = ""
    admin_username: str = ""
    admin_password: str = ""
    admin_name: str = "Admin"
    admin_route_secret: str = ""

    @field_validator("database_url")
    @classmethod
    def use_asyncpg(cls, value: str) -> str:
        return asyncpg_database_url(value)

    @field_validator("razorpay_key_id", "razorpay_key_secret", "razorpay_webhook_secret")
    @classmethod
    def strip_secret(cls, value: str) -> str:
        return value.strip().strip('"').strip("'")

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
