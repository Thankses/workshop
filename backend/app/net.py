from fastapi import Request

from app.config import Settings


def client_ip(request: Request, settings: Settings) -> str:
    peer = request.client.host if request.client is not None else "unknown"
    if not settings.trust_proxy:
        return peer
    forwarded = request.headers.get("x-forwarded-for", "")
    if not forwarded.strip():
        return peer
    return forwarded.split(",")[0].strip() or peer
