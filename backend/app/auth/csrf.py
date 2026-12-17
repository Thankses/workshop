import secrets
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request
from starlette.responses import Response

from app.config import get_settings
from app.errors import error_body

UNSAFE = {"POST", "PATCH", "PUT", "DELETE"}
CSRF_EXEMPT_PREFIXES = ("/api/v1/webhooks/",)


def _csrf_exempt(path: str) -> bool:
    return any(path == prefix.rstrip("/") or path.startswith(prefix) for prefix in CSRF_EXEMPT_PREFIXES)


def install_csrf(app: FastAPI) -> None:
    @app.middleware("http")
    async def check_csrf(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if (
            request.method in UNSAFE
            and request.url.path.startswith("/api/v1")
            and not _csrf_exempt(request.url.path)
        ):
            settings = get_settings()
            cookie = request.cookies.get(settings.csrf_cookie_name, "")
            header = request.headers.get("x-csrf-token", "")
            if not cookie or not header or not secrets.compare_digest(cookie, header):
                request_id = getattr(request.state, "request_id", "")
                body = error_body(
                    "csrf_failed",
                    "Refresh the page and try again",
                    request_id,
                )
                return Response(
                    content=_json(body),
                    status_code=403,
                    media_type="application/json",
                )
        return await call_next(request)


def _json(body: dict[str, object]) -> str:
    import json

    return json.dumps(body)
