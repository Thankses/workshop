import re
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

_SLUG = re.compile(r"[^a-z0-9]+")
_MEET = re.compile(
    r"^https://([a-zA-Z0-9-]+\.)*(meet\.google\.com|zoom\.us|zoom\.com)/"
)
_EMAIL = re.compile(r"^\S+@\S+\.\S+$")

HOST_REQUIRED = "Add the host\u2019s name, email and phone"
SELECT_HOST = "Select a host or add a new one"
EMAIL_INVALID = "Enter a valid email"
PHONE_INVALID = "Enter a valid phone"
WORKSHOP_REQUIRED = "Add the title, date and timings"
END_AFTER_START = "End time must be after the start"
VENUE_REQUIRED = "Add the venue"
MAP_HTTPS = "Map link must start with https://"
PRICES_REQUIRED = "Add the standard and early bird prices"
EARLY_LOWER = "Early bird must be lower than standard"
EARLY_DATE = "Early bird must end on or before the workshop date"
MEET_LINK = "Use a Google Meet or Zoom link (https://\u2026)"
SEATS_LOW = "Seats cannot be fewer than the people already registered"
STALE = "This workshop changed. Reload the page."
SCHEDULE = "This changes the schedule. Confirm to continue."
EMAIL_MATCH = "Email must match the account"

MODES = {"in_person": "In person", "online": "Online", "hybrid": "Hybrid"}


def slug_of(value: str) -> str:
    slug = _SLUG.sub("-", value.lower()).strip("-")[:40].strip("-")
    return slug or "workshop"


def mode_label(mode: str) -> str:
    return MODES.get(mode, mode)


def parse_clock(value: str) -> time | None:
    text = value.strip()
    if not text:
        return None
    try:
        parsed = datetime.strptime(text, "%H:%M")
    except ValueError:
        return None
    return parsed.time()


def parse_day(value: str) -> date | None:
    text = value.strip()
    if not text:
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def at_zone(day: date, clock: time, timezone: str) -> datetime:
    return datetime.combine(day, clock, tzinfo=ZoneInfo(timezone))


def https_url(value: str) -> str | None:
    text = value.strip()
    if not text:
        return None
    if text.startswith("http://"):
        return text
    if not text.startswith("https://"):
        text = "https://" + text.removeprefix("/")
    return text


def point_lines(value: str) -> list[tuple[str, str | None]]:
    rows: list[tuple[str, str | None]] = []
    for raw in value.splitlines():
        line = raw.strip()
        if not line:
            continue
        title, separator, body = line.partition(": ")
        if separator and body:
            rows.append((title.strip(), body.strip()))
        else:
            rows.append((line, None))
        if len(rows) == 3:
            break
    return rows


def cover_lines(value: str) -> list[str]:
    rows: list[str] = []
    for raw in value.splitlines():
        line = raw.strip()
        if not line:
            continue
        title, separator, body = line.partition(": ")
        if separator and body:
            rows.append(f"{title.strip()}\n{body.strip()}")
        else:
            rows.append(line)
    return rows


def line_from_cover(text: str) -> str:
    title, separator, body = text.partition("\n")
    if separator and body:
        return f"{title}: {body}"
    return title


def validate_host(name: str, email: str, phone: str) -> str | None:
    if not name.strip() or not email.strip() or not phone.strip():
        return HOST_REQUIRED
    if _EMAIL.fullmatch(email.strip()) is None:
        return EMAIL_INVALID
    return None


def validate_workshop(fields: dict[str, object]) -> str | None:
    title = str(fields.get("title", "")).strip()
    day = parse_day(str(fields.get("date", "")))
    starts = parse_clock(str(fields.get("starts", "")))
    ends = parse_clock(str(fields.get("ends", "")))
    if not title or day is None or starts is None or ends is None:
        return WORKSHOP_REQUIRED
    if ends <= starts:
        return END_AFTER_START
    mode = str(fields.get("mode", "in_person"))
    venue = str(fields.get("venue", "")).strip()
    if mode != "online" and not venue:
        return VENUE_REQUIRED
    map_url = str(fields.get("map_url", "")).strip()
    if map_url and not map_url.startswith("https://"):
        return MAP_HTTPS
    try:
        standard = int(fields.get("standard_rupees", 0))
        early = int(fields.get("early_rupees", 0))
    except (TypeError, ValueError):
        return PRICES_REQUIRED
    if standard <= 0 or early <= 0:
        return PRICES_REQUIRED
    if early >= standard:
        return EARLY_LOWER
    early_day = parse_day(str(fields.get("early_ends", "")))
    if early_day is None or early_day > day:
        return EARLY_DATE
    meet = str(fields.get("meet_url", "")).strip()
    if mode != "in_person" and meet and _MEET.match(meet) is None:
        return MEET_LINK
    seats = fields.get("seats", 0)
    if not isinstance(seats, int) or seats < 1:
        return WORKSHOP_REQUIRED
    description = str(fields.get("description", ""))
    if len(description) > 240:
        return "Description can be at most 240 characters"
    for row in cover_lines(str(fields.get("topics", ""))):
        if len(row) > 300:
            return "Each line you cover can be at most 300 characters"
    return None
