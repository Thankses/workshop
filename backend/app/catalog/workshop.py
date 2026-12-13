from datetime import datetime
from urllib.parse import quote
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.accounts import now
from app.auth.deps import CurrentUser
from app.config import get_settings
from app.models import (
    Certificate,
    CoverItem,
    FaqItem,
    Feedback,
    Host,
    Order,
    Pass,
    Registration,
    TermsClause,
    TermsVersion,
    Thanks,
    Workshop,
    WorkshopContent,
    WorkshopPoint,
    WorkshopSession,
)
from app.catalog.format import (
    clock_label,
    display_phone,
    early_is_open,
    hero_lines,
    rupee,
    split_headline,
    weekday_label,
)

_WHY_ICONS = ("chat", "code", "ship")
_HELP_ICONS = ("case", "box", "cap")
_MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _where(workshop: Workshop) -> dict[str, object]:
    venue = workshop.venue or ""
    online = workshop.mode in {"online", "hybrid"}
    in_person = workshop.mode in {"in_person", "hybrid"} and bool(venue)
    label = "Google Meet"
    href = "https://meet.google.com/"
    if workshop.meet_url and "zoom." in workshop.meet_url:
        label = "Zoom"
        href = "https://zoom.us/"
    if workshop.mode == "online":
        summary = "Online"
    elif workshop.mode == "hybrid":
        summary = f"{venue} & Online"
    else:
        summary = venue
    issued = bool(workshop.meet_url and workshop.meet_url.rstrip("/").count("/") > 2)
    return {
        "mode": workshop.mode,
        "venue": venue if in_person else None,
        "map_url": workshop.map_url if in_person else None,
        "online_label": label if online else None,
        "online_href": href if online else None,
        "summary": summary,
        "meet_issued": issued,
        "meet_url": workshop.meet_url if issued else None,
    }


def _share(workshop: Workshop, host: Host, day: str, clock: str, summary: str) -> dict[str, str]:
    settings = get_settings()
    url = f"{settings.public_app_url.rstrip('/')}/w/{workshop.slug}"
    text = f"{workshop.title} with {host.name}. {day}, {clock}. {summary}. In {workshop.language}."
    packed = f"{text} Register: {url}"
    return {
        "url": url,
        "text": text,
        "copy": packed,
        "whatsapp": "https://wa.me/?text=" + quote(packed),
        "linkedin": "https://www.linkedin.com/feed/?shareActive=true&text=" + quote(packed),
        "x": "https://twitter.com/intent/tweet?text=" + quote(text) + "&url=" + quote(url),
        "facebook": "https://www.facebook.com/sharer/sharer.php?u=" + quote(url),
    }


def _points(rows: list[WorkshopPoint], icons: tuple[str, ...]) -> list[dict[str, object]]:
    payload: list[dict[str, object]] = []
    for row in rows:
        icon = icons[row.position - 1] if row.position - 1 < len(icons) else "chat"
        payload.append(
            {
                "kicker": row.kicker,
                "title": row.title,
                "body": row.body,
                "footnote": row.footnote,
                "icon": icon,
            }
        )
    return payload


def _section(
    headline: str | None,
    intro: str | None,
    points: list[dict[str, object]],
) -> dict[str, object] | None:
    if not points and not headline:
        return None
    upright, accent = split_headline(headline or "")
    return {"upright": upright, "accent": accent, "intro": intro, "points": points}


async def workshop_payload(
    db: AsyncSession,
    workshop: Workshop,
    viewer: CurrentUser | None,
    moment: datetime | None = None,
) -> dict[str, object]:
    moment = moment or now()
    host = await db.get(Host, workshop.host_id)
    if host is None:
        raise LookupError(workshop.slug)
    content = await db.get(WorkshopContent, workshop.id)
    points = list(
        await db.scalars(
            select(WorkshopPoint)
            .where(WorkshopPoint.workshop_id == workshop.id)
            .order_by(WorkshopPoint.kind, WorkshopPoint.position)
        )
    )
    sessions = list(
        await db.scalars(
            select(WorkshopSession)
            .where(WorkshopSession.workshop_id == workshop.id, WorkshopSession.hidden.is_(False))
            .order_by(WorkshopSession.position)
        )
    )
    covers = list(
        await db.scalars(
            select(CoverItem)
            .where(CoverItem.workshop_id == workshop.id)
            .order_by(CoverItem.position)
        )
    )
    faqs = list(
        await db.scalars(
            select(FaqItem)
            .where(FaqItem.workshop_id == workshop.id, FaqItem.hidden.is_(False))
            .order_by(FaqItem.position)
        )
    )
    clauses: list[TermsClause] = []
    banner = "Draft terms, pending legal review"
    if workshop.terms_version_id is not None:
        version = await db.get(TermsVersion, workshop.terms_version_id)
        if version is not None:
            banner = version.draft_banner
        clauses = list(
            await db.scalars(
                select(TermsClause)
                .where(TermsClause.version_id == workshop.terms_version_id)
                .order_by(TermsClause.position)
            )
        )
    thanks = await db.scalar(
        select(func.count())
        .select_from(Thanks)
        .where(Thanks.host_id == host.id, Thanks.status == "confirmed")
    )
    registration_id = None
    if viewer is not None:
        registration_id = await db.scalar(
            select(Registration.id).where(
                Registration.user_id == viewer.id,
                Registration.workshop_id == workshop.id,
                Registration.status.in_(("pending", "paid")),
            )
        )

    day = weekday_label(workshop.starts_at, workshop.timezone)
    clock = (
        f"{clock_label(workshop.starts_at, workshop.timezone, minutes=False)} – "
        f"{clock_label(workshop.ends_at, workshop.timezone, minutes=False)}"
    )
    early_day = weekday_label(workshop.early_bird_ends_at, workshop.timezone)
    where = _where(workshop)
    why = [row for row in points if row.kind == "why"]
    help_rows = [row for row in points if row.kind == "help"]
    gains = [row for row in points if row.kind == "gain"]
    notes = [row.prerequisite for row in sessions if row.prerequisite]
    local_start = workshop.starts_at.astimezone(ZoneInfo(workshop.timezone))
    diploma = f"{local_start.day} {_MONTHS[local_start.month - 1]} {local_start.year}"
    photo = "/brand/host-photo.png" if host.photo_asset_id is not None else None
    first = host.name.split(" ", 1)[0]
    viewer_payload = None
    if viewer is not None:
        viewer_payload = {
            "signed_in": True,
            "name": viewer.name,
            "email": viewer.email,
            "phone": display_phone(viewer.phone_e164 or ""),
            "registration_id": str(registration_id) if registration_id else None,
        }
    certificate_copy = content.share_text if content and content.share_text else None
    cert_head = content.certificate_headline if content else None
    upright, accent = split_headline(cert_head or "")
    return {
        "slug": workshop.slug,
        "title": workshop.title,
        "status": workshop.status,
        "cancelled_banner": "Registrations are closed" if workshop.status == "cancelled" else None,
        "hero": hero_lines(workshop.title),
        "badge": content.badge if content else None,
        "host": {
            "slug": host.slug,
            "name": host.name,
            "first_name": first,
            "headline": host.headline,
            "role_line": f"{host.headline} · Workshop Host",
            "photo_url": photo,
            "initials": host.initials,
            "thanks_count": int(thanks or 0),
            "thanks_label": f"{int(thanks or 0):,} Thankses",
            "linkedin": host.linkedin,
            "github": host.github,
            "x": host.x,
            "youtube": host.youtube,
            "website": host.website,
        },
        "logo_url": "/brand/logo.png",
        "when": {
            "day": day,
            "time": clock,
            "pass": f"{day} · {clock_label(workshop.starts_at, workshop.timezone, minutes=False)}",
            "join": (
                f"{day} · {clock_label(workshop.starts_at, workshop.timezone, minutes=True)} IST"
            ),
            "diploma": diploma,
            "starts_at": workshop.starts_at.isoformat(),
        },
        "where": where,
        "language": workshop.language,
        "early_open": early_is_open(workshop.early_bird_ends_at, moment),
        "early_day": early_day,
        "early_banner": early_day.upper(),
        "checkout_test_mode": get_settings().razorpay_key_id.startswith("rzp_test_"),
        "prices": {
            "standard": rupee(workshop.standard_paise),
            "early": rupee(workshop.early_paise),
        },
        "why": _section(
            content.why_headline if content else None,
            content.why_intro if content else None,
            _points(why, _WHY_ICONS),
        ),
        "help": _section(
            content.help_headline if content else None,
            content.help_intro if content else None,
            _points(help_rows, _HELP_ICONS),
        ),
        "gains": [{"title": row.title, "body": row.body} for row in gains],
        "certificate": {"upright": upright, "accent": accent, "body": certificate_copy},
        "share": _share(workshop, host, day, clock, str(where["summary"])),
        "whatsapp_url": workshop.whatsapp_url,
        "sessions": [
            {"n": row.position, "title": row.title, "body": row.summary} for row in sessions
        ],
        "session_note": notes[0] if notes else None,
        "cover": [_cover(row.text) for row in covers],
        "faq": [{"question": row.question, "answer": row.answer} for row in faqs],
        "terms": {
            "note": banner,
            "clauses": [{"heading": row.heading, "body": row.body} for row in clauses],
        },
        "viewer": viewer_payload,
        "paths": {
            "landing": f"/w/{workshop.slug}",
            "register": f"/w/{workshop.slug}/register",
            "helps": f"/w/{workshop.slug}#helps",
            "share": f"/w/{workshop.slug}#share",
            "sessions": f"/w/{workshop.slug}/register#sessions",
            "faq": f"/w/{workshop.slug}/register#faq",
            "terms": f"/w/{workshop.slug}/register#terms",
            "appreciate": f"/hosts/{host.slug}/appreciate",
            "host": "/host",
        },
    }


def _cover(text: str) -> dict[str, str]:
    title, _, body = text.partition("\n")
    return {"title": title, "body": body}


async def registration_payload(
    db: AsyncSession,
    registration: Registration,
    workshop: Workshop,
    host: Host,
) -> dict[str, object]:
    order = await db.scalar(select(Order).where(Order.registration_id == registration.id))
    pass_row = await db.scalar(select(Pass).where(Pass.registration_id == registration.id))
    feedback = await db.get(Feedback, registration.id)
    certificate = await db.scalar(
        select(Certificate).where(Certificate.registration_id == registration.id)
    )
    moment = now()
    ended = workshop.ended_early_at is not None or moment > workshop.ends_at
    where = _where(workshop)
    day = weekday_label(workshop.starts_at, workshop.timezone)
    return {
        "id": str(registration.id),
        "status": registration.status,
        "attendee_name": registration.attendee_name,
        "email": registration.email,
        "phone": display_phone(registration.phone_e164),
        "amount": rupee(registration.amount_paise),
        "seat": registration.seat_number,
        "pass_code": pass_row.pass_code if pass_row else None,
        "pass_token": pass_row.public_token if pass_row else None,
        "receipt": order.receipt if order else None,
        "title": workshop.title,
        "language": workshop.language,
        "host_name": host.name,
        "host_first": host.name.split(" ", 1)[0],
        "host_slug": host.slug,
        "workshop_slug": workshop.slug,
        "logo_url": "/brand/logo.png",
        "when_pass": f"{day} · {clock_label(workshop.starts_at, workshop.timezone, minutes=False)}",
        "when_join": (
            f"{day} · {clock_label(workshop.starts_at, workshop.timezone, minutes=True)} IST"
        ),
        "where_summary": where["summary"],
        "where": where,
        "whatsapp_url": workshop.whatsapp_url,
        "session_ended": ended,
        "feedback": feedback is not None,
        "certificate_code": certificate.code if certificate else None,
        "paths": {
            "landing": f"/w/{workshop.slug}",
            "register": f"/w/{workshop.slug}/register",
            "appreciate": f"/hosts/{host.slug}/appreciate",
            "feedback": f"/registrations/{registration.id}/feedback",
        },
    }
