import uuid
from datetime import time
from zoneinfo import ZoneInfo

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.admin_url import admin_href
from app.auth.accounts import now
from app.auth.values import normalize_email, normalize_phone
from app.catalog.format import clock_label, weekday_label
from app.config import get_settings
from app.hosting.fields import (
    EMAIL_INVALID,
    EMAIL_MATCH,
    HOST_REQUIRED,
    MAP_HTTPS,
    PHONE_INVALID,
    SCHEDULE,
    SEATS_LOW,
    STALE,
    at_zone,
    cover_lines,
    https_url,
    line_from_cover,
    mode_label,
    parse_clock,
    parse_day,
    point_lines,
    slug_of,
    validate_host,
    validate_workshop,
)
from app.http import fail
from app.models import (
    AuditLog,
    ContentRevision,
    CoverItem,
    Host,
    HostRevision,
    Registration,
    SlugRedirect,
    TermsVersion,
    UserRole,
    Workshop,
    WorkshopContent,
    WorkshopPoint,
)

TIMEZONE = "Asia/Kolkata"


def initials_for(name: str) -> str:
    parts = [part for part in name.split() if part]
    letters = "".join(part[0] for part in parts[:2])
    return letters.upper() or "H"


def host_out(host: Host, workshops: int = 0) -> dict[str, object]:
    added = "Self" if host.added_by == "self" else "Admin"
    return {
        "id": str(host.id),
        "name": host.name,
        "headline": host.headline,
        "bio": host.bio,
        "email": host.email,
        "phone": host.phone_e164,
        "linkedin": host.linkedin,
        "github": host.github,
        "x": host.x,
        "youtube": host.youtube,
        "website": host.website,
        "slug": host.slug,
        "initials": host.initials,
        "added_by": added,
        "workshop_count": workshops,
        "version": host.version,
    }


async def host_for_user(db: AsyncSession, user_id: uuid.UUID) -> Host | None:
    return await db.scalar(select(Host).where(Host.user_id == user_id))


async def _unique_slug(
    db: AsyncSession,
    value: str,
    *,
    workshop_id: uuid.UUID | None = None,
    host_id: uuid.UUID | None = None,
) -> str:
    base = slug_of(value)
    candidate = base
    number = 2
    while True:
        workshop = await db.scalar(select(Workshop.id).where(Workshop.slug == candidate))
        host = await db.scalar(select(Host.id).where(Host.slug == candidate))
        redirect = await db.scalar(select(SlugRedirect.slug).where(SlugRedirect.slug == candidate))
        workshop_free = workshop is None or workshop == workshop_id
        host_free = host is None or host == host_id
        if workshop_free and host_free and redirect is None:
            return candidate
        suffix = f"-{number}"
        candidate = f"{base[: 40 - len(suffix)].strip('-')}{suffix}"
        number += 1


async def _registered(db: AsyncSession, workshop_id: uuid.UUID) -> int:
    count = await db.scalar(
        select(func.count())
        .select_from(Registration)
        .where(
            Registration.workshop_id == workshop_id,
            Registration.status.in_(("pending", "paid")),
        )
    )
    return int(count or 0)


def _audit(
    actor_id: uuid.UUID,
    action: str,
    entity: str,
    version: int | None,
    diff: dict[str, object],
    request_id: str,
) -> AuditLog:
    return AuditLog(
        actor_id=actor_id,
        action=action,
        entity=entity,
        version=version,
        diff=diff,
        request_id=request_id or None,
    )


async def save_host(
    db: AsyncSession,
    *,
    actor_id: uuid.UUID,
    actor_email: str,
    name: str,
    headline: str,
    email: str,
    phone: str,
    linkedin: str,
    added_by: str,
    request_id: str,
    existing: Host | None = None,
    match_account: bool = False,
    bio: str | None = None,
    github: str = "",
    x: str = "",
    youtube: str = "",
    website: str = "",
    fields_set: set[str] | None = None,
) -> Host:
    message = validate_host(name, email, phone)
    if message:
        fail(400, "validation_error", message)
    try:
        normalized = normalize_email(email)
    except ValueError:
        fail(400, "validation_error", EMAIL_INVALID)
    if match_account and normalized != actor_email.lower():
        fail(400, "validation_error", EMAIL_MATCH)
    try:
        number = normalize_phone(phone)
    except ValueError:
        fail(400, "validation_error", PHONE_INVALID)
    if number is None:
        fail(400, "validation_error", HOST_REQUIRED)
    link = https_url(linkedin)
    if link is not None and not link.startswith("https://"):
        fail(400, "validation_error", MAP_HTTPS)
    host = existing
    if host is None:
        host = Host(
            user_id=actor_id if added_by == "self" else None,
            name=name.strip(),
            headline=headline.strip() or "Workshop Host",
            email=normalized,
            phone_e164=number,
            linkedin=link,
            slug=await _unique_slug(db, name),
            initials=initials_for(name),
            added_by=added_by,
            version=1,
        )
        db.add(host)
        await db.flush()
        db.add(
            _audit(
                actor_id,
                "register_host",
                "host",
                1,
                {"host_id": str(host.id), "added_by": added_by},
                request_id,
            )
        )
    else:
        host.name = name.strip()
        host.headline = headline.strip() or "Workshop Host"
        host.email = normalized
        host.phone_e164 = number
        host.linkedin = link
        host.initials = initials_for(name)
        present = fields_set or set()
        if "bio" in present:
            host.bio = bio or None
        for key, value in (
            ("github", github),
            ("x", x),
            ("youtube", youtube),
            ("website", website),
        ):
            if key in present:
                cleaned = https_url(value)
                if cleaned is not None and not cleaned.startswith("https://"):
                    fail(400, "validation_error", MAP_HTTPS)
                setattr(host, key, cleaned)
        host.version += 1
        host.updated_at = now()
    if match_account:
        role = await db.scalar(
            select(UserRole).where(UserRole.user_id == actor_id, UserRole.role == "host")
        )
        if role is None:
            db.add(UserRole(user_id=actor_id, role="host"))
    db.add(
        HostRevision(
            host_id=host.id,
            version=host.version,
            snapshot=host_out(host),
            author_id=actor_id,
        )
    )
    await db.flush()
    return host


def editor_payload(
    workshop: Workshop,
    host: Host,
    content: WorkshopContent | None,
    points: list[WorkshopPoint],
    covers: list[CoverItem],
) -> dict[str, object]:
    zone = ZoneInfo(workshop.timezone)
    local_start = workshop.starts_at.astimezone(zone)
    local_end = workshop.ends_at.astimezone(zone)
    early = workshop.early_bird_ends_at.astimezone(zone)
    why = [row for row in points if row.kind == "why"]
    help_rows = [row for row in points if row.kind == "help"]

    def lines(rows: list[WorkshopPoint]) -> str:
        parts: list[str] = []
        for row in rows:
            if row.body:
                parts.append(f"{row.title}: {row.body}")
            else:
                parts.append(row.title)
        return "\n".join(parts)

    return {
        "id": str(workshop.id),
        "version": workshop.version,
        "status": workshop.status,
        "slug": workshop.slug,
        "created_by": workshop.created_by,
        "title": workshop.title,
        "description": workshop.description or "",
        "topics": "\n".join(line_from_cover(row.text) for row in covers),
        "date": local_start.date().isoformat(),
        "seats": workshop.seats,
        "starts": local_start.strftime("%H:%M"),
        "ends": local_end.strftime("%H:%M"),
        "mode": workshop.mode,
        "mode_label": mode_label(workshop.mode),
        "venue": workshop.venue or "",
        "map_url": workshop.map_url or "",
        "meet_url": workshop.meet_url or "",
        "language": workshop.language,
        "standard_rupees": workshop.standard_paise // 100,
        "early_rupees": workshop.early_paise // 100,
        "early_ends": early.date().isoformat(),
        "why_headline": content.why_headline if content and content.why_headline else "",
        "why_intro": content.why_intro if content and content.why_intro else "",
        "why": lines(why),
        "help_headline": content.help_headline if content and content.help_headline else "",
        "help_intro": content.help_intro if content and content.help_intro else "",
        "help": lines(help_rows),
        "registered": 0,
        "host": host_out(host),
        "when_label": (
            f"{weekday_label(workshop.starts_at, workshop.timezone)} · "
            f"{clock_label(workshop.starts_at, workshop.timezone, minutes=False)} – "
            f"{clock_label(workshop.ends_at, workshop.timezone, minutes=False)}"
        ),
        "public_path": f"/w/{workshop.slug}",
        "edit_path": (
            admin_href("workshops", workshop.id, "edit")
            if workshop.created_by == "admin"
            else f"/host/workshops/{workshop.id}/edit"
        ),
    }


def _values(body: dict[str, object]) -> dict[str, object]:
    mode = str(body.get("mode", "in_person"))
    if mode not in {"in_person", "online", "hybrid"}:
        mode = "in_person"
    meet = https_url(str(body.get("meet_url", ""))) or ""
    venue_map = https_url(str(body.get("map_url", ""))) or ""
    if mode == "in_person":
        meet = ""
    if mode == "online":
        body = {**body, "venue": ""}
    return {
        **body,
        "mode": mode,
        "title": str(body.get("title", "")).strip(),
        "description": str(body.get("description", "")).strip(),
        "venue": str(body.get("venue", "")).strip() if mode != "online" else "",
        "map_url": venue_map if mode != "online" else "",
        "meet_url": meet,
        "language": str(body.get("language", "")).strip() or "English",
        "topics": str(body.get("topics", "")),
        "why": str(body.get("why", "")),
        "help": str(body.get("help", "")),
        "why_headline": str(body.get("why_headline", "")).strip(),
        "why_intro": str(body.get("why_intro", "")).strip(),
        "help_headline": str(body.get("help_headline", "")).strip(),
        "help_intro": str(body.get("help_intro", "")).strip(),
    }


async def _apply(
    db: AsyncSession,
    workshop: Workshop,
    host: Host,
    fields: dict[str, object],
    actor_id: uuid.UUID,
    *,
    bump: bool = True,
) -> None:
    message = validate_workshop(fields)
    if message:
        fail(400, "validation_error", message)
    day = parse_day(str(fields["date"]))
    starts = parse_clock(str(fields["starts"]))
    ends = parse_clock(str(fields["ends"]))
    early_day = parse_day(str(fields["early_ends"]))
    if day is None or starts is None or ends is None or early_day is None:
        fail(400, "validation_error", "Add the title, date and timings")
    registered = await _registered(db, workshop.id)
    seats = int(fields["seats"])
    if seats < registered:
        fail(400, "validation_error", SEATS_LOW)
    changed = (
        workshop.starts_at != at_zone(day, starts, TIMEZONE)
        or workshop.ends_at != at_zone(day, ends, TIMEZONE)
        or (workshop.venue or "") != str(fields["venue"])
        or (workshop.meet_url or "") != str(fields["meet_url"])
    )
    if (
        workshop.status == "published"
        and registered
        and changed
        and not fields.get("confirm_schedule")
    ):
        fail(409, "schedule_change", SCHEDULE)
    if workshop.status == "draft":
        workshop.slug = await _unique_slug(db, str(fields["title"]), workshop_id=workshop.id)
    workshop.title = str(fields["title"])
    workshop.description = str(fields["description"]) or None
    workshop.starts_at = at_zone(day, starts, TIMEZONE)
    workshop.ends_at = at_zone(day, ends, TIMEZONE)
    workshop.seats = seats
    workshop.mode = str(fields["mode"])
    workshop.venue = str(fields["venue"]) or None
    workshop.map_url = str(fields["map_url"]) or None
    workshop.meet_url = str(fields["meet_url"]) or None
    workshop.language = str(fields["language"])
    workshop.standard_paise = int(fields["standard_rupees"]) * 100
    workshop.early_paise = int(fields["early_rupees"]) * 100
    workshop.early_bird_ends_at = at_zone(early_day, time(23, 59, 59), TIMEZONE)
    if bump:
        workshop.version += 1
    workshop.updated_at = now()
    content = await db.get(WorkshopContent, workshop.id)
    if content is None:
        content = WorkshopContent(workshop_id=workshop.id)
        db.add(content)
    content.why_headline = str(fields["why_headline"]) or None
    content.why_intro = str(fields["why_intro"]) or None
    content.help_headline = str(fields["help_headline"]) or None
    content.help_intro = str(fields["help_intro"]) or None
    content.updated_at = now()
    await db.execute(
        delete(WorkshopPoint).where(
            WorkshopPoint.workshop_id == workshop.id,
            WorkshopPoint.kind.in_(("why", "help")),
        )
    )
    await db.execute(delete(CoverItem).where(CoverItem.workshop_id == workshop.id))
    await db.flush()
    for position, text in enumerate(cover_lines(str(fields["topics"])), start=1):
        db.add(CoverItem(workshop_id=workshop.id, position=position, text=text))
    for kind, raw in (("why", str(fields["why"])), ("help", str(fields["help"]))):
        for position, (title, body) in enumerate(point_lines(raw), start=1):
            db.add(
                WorkshopPoint(
                    workshop_id=workshop.id,
                    kind=kind,
                    position=position,
                    title=title,
                    body=body,
                )
            )
    db.add(
        ContentRevision(
            workshop_id=workshop.id,
            version=workshop.version,
            snapshot={"title": workshop.title, "status": workshop.status},
            author_id=actor_id,
            published=workshop.status == "published",
        )
    )
    await db.flush()


async def create_workshop(
    db: AsyncSession,
    host: Host,
    created_by: str,
    fields: dict[str, object],
    actor_id: uuid.UUID,
    request_id: str,
) -> Workshop:
    existing = await db.scalar(select(func.count()).select_from(Workshop))
    if existing:
        fail(409, "conflict", "One workshop is already hosted. Edit the current session.")
    cleaned = _values(fields)
    message = validate_workshop(cleaned)
    if message:
        fail(400, "validation_error", message)
    day = parse_day(str(cleaned["date"]))
    starts = parse_clock(str(cleaned["starts"]))
    ends = parse_clock(str(cleaned["ends"]))
    early_day = parse_day(str(cleaned["early_ends"]))
    if day is None or starts is None or ends is None or early_day is None:
        fail(400, "validation_error", "Add the title, date and timings")
    terms = await db.scalar(select(TermsVersion).order_by(TermsVersion.version.desc()))
    workshop = Workshop(
        host_id=host.id,
        slug=await _unique_slug(db, str(cleaned["title"])),
        status="draft",
        created_by=created_by,
        timezone=TIMEZONE,
        title=str(cleaned["title"]),
        description=str(cleaned["description"]) or None,
        starts_at=at_zone(day, starts, TIMEZONE),
        ends_at=at_zone(day, ends, TIMEZONE),
        seats=int(cleaned["seats"]),
        mode=str(cleaned["mode"]),
        venue=str(cleaned["venue"]) or None,
        map_url=str(cleaned["map_url"]) or None,
        meet_url=str(cleaned["meet_url"]) or None,
        language=str(cleaned["language"]),
        standard_paise=int(cleaned["standard_rupees"]) * 100,
        early_paise=int(cleaned["early_rupees"]) * 100,
        early_bird_ends_at=at_zone(early_day, time(23, 59, 59), TIMEZONE),
        terms_version_id=terms.id if terms else None,
        version=1,
    )
    db.add(workshop)
    await db.flush()
    await _apply(
        db,
        workshop,
        host,
        {**cleaned, "confirm_schedule": True},
        actor_id,
        bump=False,
    )
    db.add(
        _audit(
            actor_id,
            "create_workshop",
            "workshop",
            workshop.version,
            {"workshop_id": str(workshop.id), "created_by": created_by},
            request_id,
        )
    )
    await db.flush()
    return workshop


async def load_editor(db: AsyncSession, workshop: Workshop) -> dict[str, object]:
    host = await db.get(Host, workshop.host_id)
    if host is None:
        fail(404, "not_found", "This workshop is not published")
    content = await db.get(WorkshopContent, workshop.id)
    points = list(
        (
            await db.scalars(
                select(WorkshopPoint)
                .where(WorkshopPoint.workshop_id == workshop.id)
                .order_by(WorkshopPoint.kind, WorkshopPoint.position)
            )
        ).all()
    )
    covers = list(
        (
            await db.scalars(
                select(CoverItem)
                .where(CoverItem.workshop_id == workshop.id)
                .order_by(CoverItem.position)
            )
        ).all()
    )
    payload = editor_payload(workshop, host, content, points, covers)
    payload["registered"] = await _registered(db, workshop.id)
    payload["public_url"] = f"{get_settings().public_app_url.rstrip('/')}/w/{workshop.slug}"
    return payload


async def update_workshop(
    db: AsyncSession,
    workshop: Workshop,
    fields: dict[str, object],
    actor_id: uuid.UUID,
    request_id: str,
) -> dict[str, object]:
    version = fields.get("version")
    if not isinstance(version, int) or version != workshop.version:
        fail(409, "conflict", STALE)
    host = await db.get(Host, workshop.host_id)
    if host is None:
        fail(404, "not_found", "This workshop is not published")
    await _apply(db, workshop, host, _values(fields), actor_id)
    db.add(
        _audit(
            actor_id,
            "save_workshop",
            "workshop",
            workshop.version,
            {"workshop_id": str(workshop.id), "status": workshop.status},
            request_id,
        )
    )
    await db.flush()
    return await load_editor(db, workshop)


async def set_status(
    db: AsyncSession,
    workshop: Workshop,
    status: str,
    actor_id: uuid.UUID,
    request_id: str,
) -> dict[str, object]:
    if status == "published":
        payload = await load_editor(db, workshop)
        message = validate_workshop(payload)
        if message:
            fail(400, "validation_error", message)
        if get_settings().host_approval_required:
            status = "pending_review"
    workshop.status = status
    workshop.version += 1
    workshop.updated_at = now()
    db.add(
        ContentRevision(
            workshop_id=workshop.id,
            version=workshop.version,
            snapshot={"status": status, "slug": workshop.slug},
            author_id=actor_id,
            published=status == "published",
        )
    )
    db.add(
        _audit(
            actor_id,
            "publish" if status in {"published", "pending_review"} else "unpublish",
            "workshop",
            workshop.version,
            {"workshop_id": str(workshop.id), "status": status},
            request_id,
        )
    )
    await db.flush()
    return await load_editor(db, workshop)


def summary_row(workshop: Workshop, host: Host) -> dict[str, object]:
    return {
        "id": str(workshop.id),
        "title": workshop.title,
        "slug": workshop.slug,
        "status": workshop.status,
        "host_id": str(host.id),
        "host_name": host.name,
        "created_by": "Admin" if workshop.created_by == "admin" else "Host",
        "when_label": (
            f"{weekday_label(workshop.starts_at, workshop.timezone)} · "
            f"{clock_label(workshop.starts_at, workshop.timezone, minutes=False)}"
        ),
        "public_path": f"/w/{workshop.slug}",
        "edit_path": (
            admin_href("workshops", workshop.id, "edit")
            if workshop.created_by == "admin"
            else f"/host/workshops/{workshop.id}/edit"
        ),
        "version": workshop.version,
    }
