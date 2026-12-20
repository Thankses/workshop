from datetime import datetime
from zoneinfo import ZoneInfo

_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def in_zone(moment: datetime, timezone: str) -> datetime:
    return moment.astimezone(ZoneInfo(timezone))


def weekday_label(moment: datetime, timezone: str) -> str:
    local = in_zone(moment, timezone)
    return f"{_WEEKDAYS[local.weekday()]}, {local.day} {_MONTHS[local.month - 1]}"


def clock_label(moment: datetime, timezone: str, *, minutes: bool) -> str:
    local = in_zone(moment, timezone)
    hour = local.hour % 12 or 12
    suffix = "AM" if local.hour < 12 else "PM"
    if minutes or local.minute:
        return f"{hour}:{local.minute:02d} {suffix}"
    return f"{hour} {suffix}"


def rupee(paise: int) -> str:
    if paise % 100 == 0:
        return f"₹{paise // 100}"
    return f"₹{paise / 100:.2f}"


def early_is_open(ends_at: datetime, moment: datetime) -> bool:
    if ends_at.tzinfo is None and moment.tzinfo is not None:
        ends_at = ends_at.replace(tzinfo=moment.tzinfo)
    elif moment.tzinfo is None and ends_at.tzinfo is not None:
        moment = moment.replace(tzinfo=ends_at.tzinfo)
    return moment <= ends_at


def split_headline(text: str) -> tuple[str, str | None]:
    if ". " not in text:
        return text, None
    left, right = text.split(". ", 1)
    return f"{left}.", right


def display_phone(value: str | None) -> str:
    if not value:
        return ""
    if value.startswith("+91") and len(value) == 13 and value[1:].isdigit():
        national = value[3:]
        return f"+91 {national[:5]} {national[5:]}"
    return value


def hero_lines(title: str) -> dict[str, object]:
    if title == "Master Claude.ai, Claude Code & Claude Ship":
        return {
            "accent": "Master",
            "landing_lines": ["Claude.ai,", "Claude Code &", "Claude Ship"],
            "register": "seed",
        }
    parts = title.split(" ", 1)
    rest = parts[1] if len(parts) > 1 else ""
    return {
        "accent": parts[0],
        "landing_lines": [rest] if rest else [],
        "register": "plain",
    }
