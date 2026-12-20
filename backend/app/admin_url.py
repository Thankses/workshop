import hashlib
import hmac

from app.config import get_settings

_SEED = b"thankses-admin-route"


def admin_slug(secret: str | None = None) -> str:
    raw = (secret if secret is not None else get_settings().admin_route_secret).strip()
    if not raw:
        return "admin"
    return hmac.new(raw.encode(), _SEED, hashlib.sha256).hexdigest()[:24]


def admin_href(*parts: object) -> str:
    extra = "/".join(str(part).strip("/") for part in parts if str(part).strip("/"))
    slug = admin_slug()
    return f"/{slug}/{extra}" if extra else f"/{slug}"
