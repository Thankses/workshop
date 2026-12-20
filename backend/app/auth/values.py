import re

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_E164 = re.compile(r"^\+[1-9]\d{7,14}$")
_INDIA_LOCAL = re.compile(r"^[6-9]\d{9}$")


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    if _EMAIL.fullmatch(email) is None:
        raise ValueError("invalid email")
    return email


def normalize_phone(value: str | None) -> str | None:
    if value is None:
        return None
    raw = value.strip().replace(" ", "").replace("\u00a0", "").replace("-", "")
    if raw == "":
        return None
    if _INDIA_LOCAL.fullmatch(raw):
        raw = "+91" + raw
    if _E164.fullmatch(raw) is None:
        raise ValueError("invalid phone")
    return raw


def safe_next(value: str | None) -> str:
    if value is None:
        return "/account"
    path = value.strip()
    if not path.startswith("/") or path.startswith("//") or "\\" in path:
        return "/account"
    return path
