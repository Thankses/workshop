from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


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
    host_approval_required: bool = False
    apple_sign_in_enabled: bool = False
    admin_email: str = ""
    admin_username: str = ""
    admin_password: str = ""
    admin_name: str = "Admin"

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
