from fastapi import Response

from app.config import Settings


def _domain(settings: Settings) -> str | None:
    domain = settings.session_cookie_domain.strip()
    return domain or None


def set_session_cookie(response: Response, settings: Settings, secret: str, max_age: int) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=secret,
        max_age=max_age,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
        domain=_domain(settings),
    )


def set_csrf_cookie(response: Response, settings: Settings, token: str, max_age: int) -> None:
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=token,
        max_age=max_age,
        httponly=False,
        secure=settings.session_cookie_secure,
        samesite="lax",
        path="/",
        domain=_domain(settings),
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        domain=_domain(settings),
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite="lax",
    )
