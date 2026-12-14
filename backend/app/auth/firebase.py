import json
import logging
from dataclasses import dataclass
from pathlib import Path

from firebase_admin import auth, credentials, get_app, initialize_app
from firebase_admin.exceptions import FirebaseError

from app.auth.values import normalize_email
from app.config import Settings, get_settings

logger = logging.getLogger("thankses.auth")


class AuthNotConfiguredError(Exception):
    pass


class InvalidTokenError(Exception):
    pass


@dataclass(frozen=True)
class VerifiedIdentity:
    uid: str
    email: str
    name: str


_ready = False


def _certificate(settings: Settings) -> credentials.Certificate:
    raw = settings.firebase_service_account_json.strip()
    if raw:
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise AuthNotConfiguredError from exc
        if not isinstance(payload, dict):
            raise AuthNotConfiguredError
        return credentials.Certificate(payload)
    path = Path(settings.firebase_service_account_path)
    if not settings.firebase_service_account_path or not path.is_file():
        raise AuthNotConfiguredError
    return credentials.Certificate(str(path))


def _application() -> object:
    global _ready
    if _ready:
        return get_app()
    try:
        cert = _certificate(get_settings())
    except (OSError, ValueError, TypeError) as exc:
        raise AuthNotConfiguredError from exc
    try:
        initialize_app(cert)
    except ValueError:
        pass
    _ready = True
    return get_app()


def identity_from_token(token: str) -> VerifiedIdentity:
    try:
        application = _application()
        decoded: dict[str, object] = auth.verify_id_token(token, app=application)
    except AuthNotConfiguredError:
        raise
    except (FirebaseError, ValueError) as exc:
        logger.info("token rejected: %s", type(exc).__name__)
        raise InvalidTokenError from exc
    uid = decoded.get("uid")
    email = decoded.get("email")
    verified = decoded.get("email_verified") is True
    if not isinstance(uid, str) or not isinstance(email, str) or not verified:
        raise InvalidTokenError
    try:
        normalized = normalize_email(email)
    except ValueError as exc:
        raise InvalidTokenError from exc
    raw_name = decoded.get("name")
    name = raw_name.strip() if isinstance(raw_name, str) else ""
    return VerifiedIdentity(uid=uid, email=normalized, name=name)


def email_sign_in_link(email: str, continue_url: str) -> str:
    application = _application()
    settings = auth.ActionCodeSettings(url=continue_url, handle_code_in_app=True)
    link = auth.generate_sign_in_with_email_link(email, settings, app=application)
    if not isinstance(link, str) or not link:
        raise AuthNotConfiguredError
    return link
