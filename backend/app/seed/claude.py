import hashlib
import secrets
from datetime import datetime
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    ContentRevision,
    CoverItem,
    FaqItem,
    Host,
    HostLedger,
    MediaAsset,
    MediaUsage,
    Order,
    Pass,
    Payment,
    Registration,
    TermsClause,
    TermsVersion,
    User,
    UserRole,
    Workshop,
    WorkshopContent,
    WorkshopPoint,
    WorkshopSession,
)

BRAND = Path(__file__).resolve().parent / "brand"
SEED_TITLE = "Master Claude.ai, Claude Code & Claude Ship"
SESSION_NOTE = (
    "Before you register: Claude Ship is available on Claude Team and Enterprise plans "
    "for GitHub repositories. Claude Code needs a paid Claude plan or API credits."
)

_TERMS: tuple[tuple[str, str], ...] = (
    (
        "Registration",
        "A seat is confirmed only after successful payment. Each pass is for one named attendee.",
    ),
    (
        "Fee and payment",
        "The fee is ₹249, or ₹199 under the Early Bird Benefit, including GST. "
        "Razorpay processes payments directly; Thankses never stores your card or UPI PIN.",
    ),
    (
        "Early Bird features",
        "Early Bird registrants may be featured in testimonials with their profile, only with "
        "their written permission. Testimonials are your own honest words. You can withdraw "
        "permission at any time by writing to hello@thankses.com. Anyone under 18 is featured "
        "only with a parent or guardian’s consent.",
    ),
    (
        "Cancellation and refund",
        "Cancel at least 24 hours before the start for a full refund. If the organiser cancels "
        "the workshop, you receive a full refund.",
    ),
    (
        "Age and consent",
        "If you are under 18, a parent or guardian must register and consent for you. Claude "
        "accounts are only for people aged 18 or over, so under-18 participants follow the "
        "hands-on parts as a demonstration.",
    ),
    (
        "Tools and access",
        "Claude Code needs a paid Claude plan or API credits. Claude Ship is available on "
        "Claude Team and Enterprise plans for GitHub repositories. These are not included in "
        "the fee.",
    ),
    (
        "Schedule changes",
        "The date, time or venue may change. Registered attendees will be told by email.",
    ),
    (
        "Certificate",
        "A certificate of participation is issued only to registered attendees who attend.",
    ),
    (
        "Your details",
        "Your name, email and phone number are used to run the workshop and to send your pass, "
        "receipt and joining details.",
    ),
    (
        "Conduct and content",
        "Be respectful. Do not record or share sessions or materials without permission.",
    ),
    (
        "Contributions",
        "The Appreciation Gift is voluntary and separate from the workshop fee.",
    ),
    ("Contact", "hello@thankses.com"),
)


def _png_size(data: bytes) -> tuple[int, int]:
    if data[12:16] != b"IHDR":
        raise ValueError("Brand file is not a PNG")
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def _asset(path: Path, alt: str) -> MediaAsset:
    data = path.read_bytes()
    width, height = _png_size(data)
    return MediaAsset(
        content_hash=hashlib.sha256(data).hexdigest(),
        mime="image/png",
        alt=alt,
        width=width,
        height=height,
        byte_size=len(data),
    )


async def seed_claude(session: AsyncSession) -> bool:
    existing = await session.scalar(select(Workshop.id).where(Workshop.slug == "claude-workshop"))
    if existing is not None:
        return False

    logo = _asset(BRAND / "logo.png", "Thankses")
    photo = _asset(BRAND / "host-photo.png", "Jobin Selvanose")
    session.add_all([logo, photo])
    await session.flush()

    jobin = Host(
        name="Jobin Selvanose",
        headline="AI Expert Engineer",
        email="jobin@thankses.com",
        phone_e164="+919000000001",
        linkedin="https://linkedin.com/in/jobinselvanose",
        github="https://github.com/jobinselvanose",
        x="https://x.com/jobinselvanose",
        youtube="https://youtube.com/@jobinselvanose",
        website="https://jobinselvanose.dev",
        photo_asset_id=photo.id,
        initials="JS",
        slug="jobin-selvanose",
        added_by="admin",
    )
    meera = Host(
        name="Meera Nair",
        headline="Product Designer",
        email="meera@studio.in",
        phone_e164="+919000000002",
        initials="MN",
        slug="meera-nair",
        added_by="self",
    )
    session.add_all([jobin, meera])
    await session.flush()
    session.add(MediaUsage(asset_id=photo.id, target_type="host", target_id=jobin.id, slot="photo"))

    terms = TermsVersion(
        version=1,
        draft_banner="Draft terms, pending legal review. Governed by the laws of India.",
    )
    session.add(terms)
    await session.flush()
    for position, (heading, body) in enumerate(_TERMS, start=1):
        session.add(
            TermsClause(version_id=terms.id, position=position, heading=heading, body=body)
        )

    workshop = Workshop(
        host_id=jobin.id,
        slug="claude-workshop",
        status="published",
        created_by="admin",
        timezone="Asia/Kolkata",
        title=SEED_TITLE,
        description=(
            "Learn Claude.ai, Claude Code and Claude Ship in one morning. "
            "For college students from any stream."
        ),
        starts_at=datetime.fromisoformat("2026-12-14T10:00:00+05:30"),
        ends_at=datetime.fromisoformat("2026-12-14T13:00:00+05:30"),
        seats=100,
        mode="hybrid",
        venue="Indiranagar, BLR",
        map_url="https://www.google.com/maps/search/?api=1&query=Indiranagar%2C+Bengaluru",
        language="Malayalam + English",
        standard_paise=24900,
        early_paise=19900,
        early_bird_ends_at=datetime.fromisoformat("2026-12-10T23:59:59+05:30"),
        terms_version_id=terms.id,
    )
    session.add(workshop)
    await session.flush()
    session.add(
        MediaUsage(
            asset_id=logo.id,
            target_type="workshop",
            target_id=workshop.id,
            slot="logo",
        )
    )

    session.add(
        WorkshopContent(
            workshop_id=workshop.id,
            badge="Special Edition for College Students · With Certificate",
            why_headline="Three Claude tools. One morning.",
            why_intro="For college students from any stream, taught in Malayalam and English.",
            help_headline="Beyond the morning. Your next step.",
            help_intro="Skills and talking points you can carry into what comes next.",
            certificate_headline="Your name here. Your proof.",
            share_text=(
                "Attend the workshop and receive a Thankses certificate of participation "
                "with a unique Certificate ID."
            ),
            seo_title=SEED_TITLE,
            seo_description=(
                "A live workshop with Jobin Selvanose on Claude.ai, Claude Code and Claude Ship."
            ),
        )
    )
    points: list[WorkshopPoint] = [
        WorkshopPoint(
            workshop_id=workshop.id,
            kind="why",
            position=1,
            kicker="Session 1",
            title="Claude.ai",
            body="Ask better questions, work with your own notes and files, and check the answers.",
            footnote="No coding needed",
        ),
        WorkshopPoint(
            workshop_id=workshop.id,
            kind="why",
            position=2,
            kicker="Session 2",
            title="Claude Code",
            body="Set up a project, plan before editing, then review and test the changes.",
            footnote="Basic Git helps",
        ),
        WorkshopPoint(
            workshop_id=workshop.id,
            kind="why",
            position=3,
            kicker="Session 3",
            title="Claude Ship",
            body="See how pull requests get reviewed and routine fixes get handled.",
            footnote="Needs Team or Enterprise to use",
        ),
        WorkshopPoint(
            workshop_id=workshop.id,
            kind="help",
            position=1,
            kicker="Internship",
            title="Apply with something to show",
            body=(
                "Practise planning, reviewing and testing a change, "
                "and talk about it when you apply."
            ),
            footnote="Add your certificate ID to your résumé",
        ),
        WorkshopPoint(
            workshop_id=workshop.id,
            kind="help",
            position=2,
            kicker="Product Development",
            title="Start building your idea",
            body="Learn to plan first, build with Claude Code, then check that it works.",
            footnote="Keep going with the starter kit",
        ),
        WorkshopPoint(
            workshop_id=workshop.id,
            kind="help",
            position=3,
            kicker="Campus Interview",
            title="Explain how you use AI",
            body="Get ready to describe what you asked, what you got and how you verified it.",
            footnote="Practise your answers after the session",
        ),
        WorkshopPoint(
            workshop_id=workshop.id,
            kind="gain",
            position=1,
            title="Learn live",
            body="Ask Jobin your questions in the open Q&A.",
        ),
        WorkshopPoint(
            workshop_id=workshop.id,
            kind="gain",
            position=2,
            title="Take it with you",
            body="A downloadable starter kit to keep practising.",
        ),
        WorkshopPoint(
            workshop_id=workshop.id,
            kind="gain",
            position=3,
            title="Show it",
            body=(
                "A certificate of participation with its own ID, "
                "unlocked once you share feedback."
            ),
        ),
        WorkshopPoint(
            workshop_id=workshop.id,
            kind="gain",
            position=4,
            title="Low risk",
            body="Full refund if you cancel 24 hours before.",
        ),
    ]
    sessions = [
        WorkshopSession(
            workshop_id=workshop.id,
            position=1,
            title="Claude.ai",
            summary="Ask better questions, work with your own notes and files, and check the answers.",
            icon="chat",
        ),
        WorkshopSession(
            workshop_id=workshop.id,
            position=2,
            title="Claude Code",
            summary="Set up a project, plan before editing, then review and test the changes.",
            icon="code",
        ),
        WorkshopSession(
            workshop_id=workshop.id,
            position=3,
            title="Claude Ship",
            summary="See how pull requests get reviewed and routine fixes get handled.",
            prerequisite=SESSION_NOTE,
            icon="ship",
        ),
    ]
    covers = [
        CoverItem(
            workshop_id=workshop.id,
            position=1,
            text="Creator appreciation loops\nNon-custodial Thankses links and smart QR standees.",
        ),
        CoverItem(
            workshop_id=workshop.id,
            position=2,
            text="Razorpay & UPI payouts\nSingle-tap checkout and instant digital entry passes.",
        ),
        CoverItem(
            workshop_id=workshop.id,
            position=3,
            text="Open Q&A\nWith Jobin Selvanose, plus a downloadable starter kit.",
        ),
    ]
    faqs = [
        FaqItem(
            workshop_id=workshop.id,
            position=1,
            question="Which language is it taught in?",
            answer="A combination of Malayalam and English.",
        ),
        FaqItem(
            workshop_id=workshop.id,
            position=2,
            question="Do I need to know how to code?",
            answer=(
                "The Claude session needs no coding. Claude Code and Claude Ship are easier "
                "if you know basic Git and have seen a pull request."
            ),
        ),
        FaqItem(
            workshop_id=workshop.id,
            position=3,
            question="What should I keep ready?",
            answer=(
                "A laptop, stable internet, and a Google account for Meet. "
                "A Claude account if you want to try things live."
            ),
        ),
        FaqItem(
            workshop_id=workshop.id,
            position=4,
            question="How do I get my certificate?",
            answer=(
                "When the session ends we email you an appreciation link automatically, and you "
                "can request it again from your confirmation page. Sharing your feedback is "
                "required to view and download your certificate."
            ),
        ),
        FaqItem(
            workshop_id=workshop.id,
            position=5,
            question="Refund & privacy policy",
            answer=(
                "Cancel at least 24 hours before start for a full refund. Razorpay processes "
                "payments directly; Thankses never stores your card or UPI PIN."
            ),
        ),
    ]
    session.add_all(points)
    session.add_all(sessions)
    session.add_all(covers)
    session.add_all(faqs)
    session.add(
        ContentRevision(
            workshop_id=workshop.id,
            version=1,
            snapshot={"source": "seed"},
            published=True,
        )
    )

    attendee = User(
        firebase_uid="seed:claude-attendee",
        email="rohan@studio.in",
        email_verified=True,
        name="Rohan Kulkarni",
        phone_e164="+919876543210",
    )
    session.add(attendee)
    await session.flush()
    session.add(UserRole(user_id=attendee.id, role="attendee"))
    registration = Registration(
        user_id=attendee.id,
        workshop_id=workshop.id,
        plan="standard",
        amount_paise=24900,
        status="paid",
        attendee_name="Rohan Kulkarni",
        email="rohan@studio.in",
        phone_e164="+919876543210",
        seat_number=42,
    )
    session.add(registration)
    await session.flush()
    order = Order(
        purpose="registration",
        registration_id=registration.id,
        razorpay_order_id="seed_claude_order",
        amount_paise=24900,
        status="paid",
    )
    session.add(order)
    await session.flush()
    payment = Payment(
        order_id=order.id,
        razorpay_payment_id="seed_claude_payment",
        status="captured",
        amount_paise=24900,
    )
    session.add(payment)
    session.add(
        Pass(registration_id=registration.id, public_token=secrets.token_urlsafe(32))
    )
    await session.flush()
    session.add(
        HostLedger(
            host_id=jobin.id,
            payment_id=payment.id,
            gross_paise=24900,
            host_share_paise=None,
            kind="registration",
        )
    )
    return True
