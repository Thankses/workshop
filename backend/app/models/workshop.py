import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, Timestamped

_HTTPS = "LIKE 'https://%'"


class MediaAsset(Timestamped, Base):
    __tablename__ = "media_assets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    content_hash: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    mime: Mapped[str] = mapped_column(Text, nullable=False)
    alt: Mapped[str] = mapped_column(Text, nullable=False)
    width: Mapped[int] = mapped_column(Integer, nullable=False)
    height: Mapped[int] = mapped_column(Integer, nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)


class Host(Timestamped, Base):
    __tablename__ = "hosts"
    __table_args__ = (
        CheckConstraint("added_by IN ('self', 'admin')", name="added_by"),
        CheckConstraint(f"linkedin IS NULL OR linkedin {_HTTPS}", name="linkedin_https"),
        CheckConstraint(f"github IS NULL OR github {_HTTPS}", name="github_https"),
        CheckConstraint(f"x IS NULL OR x {_HTTPS}", name="x_https"),
        CheckConstraint(f"youtube IS NULL OR youtube {_HTTPS}", name="youtube_https"),
        CheckConstraint(f"website IS NULL OR website {_HTTPS}", name="website_https"),
        CheckConstraint(
            "focal_x IS NULL OR (focal_x >= 0 AND focal_x <= 1)",
            name="focal_x",
        ),
        CheckConstraint(
            "focal_y IS NULL OR (focal_y >= 0 AND focal_y <= 1)",
            name="focal_y",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id"), unique=True
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    headline: Mapped[str] = mapped_column(Text, nullable=False)
    bio: Mapped[str | None] = mapped_column(Text)
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    phone_e164: Mapped[str] = mapped_column(Text, nullable=False)
    linkedin: Mapped[str | None] = mapped_column(Text)
    github: Mapped[str | None] = mapped_column(Text)
    x: Mapped[str | None] = mapped_column(Text)
    youtube: Mapped[str | None] = mapped_column(Text)
    website: Mapped[str | None] = mapped_column(Text)
    photo_asset_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("media_assets.id")
    )
    focal_x: Mapped[float | None] = mapped_column()
    focal_y: Mapped[float | None] = mapped_column()
    initials: Mapped[str | None] = mapped_column(Text)
    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    added_by: Mapped[str] = mapped_column(Text, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))


class TermsVersion(Base):
    __tablename__ = "terms_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    version: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    draft_banner: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        server_default=text("'Draft terms, pending legal review'"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class TermsClause(Base):
    __tablename__ = "terms_clauses"
    __table_args__ = (UniqueConstraint("version_id", "position"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    version_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("terms_versions.id", ondelete="CASCADE"),
        nullable=False,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    heading: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)


class Workshop(Timestamped, Base):
    __tablename__ = "workshops"
    __table_args__ = (
        CheckConstraint(
            "status IN ('draft', 'published', 'cancelled', 'pending_review')",
            name="status",
        ),
        CheckConstraint("mode IN ('in_person', 'online', 'hybrid')", name="mode"),
        CheckConstraint("created_by IN ('host', 'admin')", name="created_by"),
        CheckConstraint("ends_at > starts_at", name="ends_after_start"),
        CheckConstraint("seats >= 1", name="seats"),
        CheckConstraint(
            "standard_paise > 0 AND early_paise > 0 AND early_paise < standard_paise",
            name="prices",
        ),
        CheckConstraint(
            "((early_bird_ends_at AT TIME ZONE timezone)::date) "
            "<= ((starts_at AT TIME ZONE timezone)::date)",
            name="early_bird_date",
        ),
        CheckConstraint(
            "description IS NULL OR char_length(description) <= 240",
            name="description_length",
        ),
        CheckConstraint("char_length(slug) <= 40", name="slug_length"),
        CheckConstraint(f"map_url IS NULL OR map_url {_HTTPS}", name="map_https"),
        CheckConstraint(
            "meet_url IS NULL OR meet_url ~ "
            "'^https://([a-zA-Z0-9-]+\\.)*(meet\\.google\\.com|zoom\\.us|zoom\\.com)/'",
            name="meet_url",
        ),
        CheckConstraint(f"whatsapp_url IS NULL OR whatsapp_url {_HTTPS}", name="whatsapp_https"),
        CheckConstraint("refund_cutoff_hours >= 0", name="refund_cutoff"),
        CheckConstraint("version >= 1", name="version"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    host_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hosts.id"), nullable=False, index=True
    )
    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, server_default=text("'draft'"))
    created_by: Mapped[str] = mapped_column(Text, nullable=False)
    timezone: Mapped[str] = mapped_column(
        Text, nullable=False, server_default=text("'Asia/Kolkata'")
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    seats: Mapped[int] = mapped_column(Integer, nullable=False)
    mode: Mapped[str] = mapped_column(Text, nullable=False)
    venue: Mapped[str | None] = mapped_column(Text)
    map_url: Mapped[str | None] = mapped_column(Text)
    meet_url: Mapped[str | None] = mapped_column(Text)
    language: Mapped[str] = mapped_column(Text, nullable=False)
    standard_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    early_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    early_bird_ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    whatsapp_url: Mapped[str | None] = mapped_column(Text)
    terms_version_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("terms_versions.id")
    )
    refund_cutoff_hours: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("24")
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("1"))
    ended_early_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SlugRedirect(Base):
    __tablename__ = "slug_redirects"

    slug: Mapped[str] = mapped_column(Text, primary_key=True)
    workshop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workshops.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class WorkshopContent(Timestamped, Base):
    __tablename__ = "workshop_content"

    workshop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workshops.id", ondelete="CASCADE"), primary_key=True
    )
    badge: Mapped[str | None] = mapped_column(Text)
    why_headline: Mapped[str | None] = mapped_column(Text)
    why_intro: Mapped[str | None] = mapped_column(Text)
    help_headline: Mapped[str | None] = mapped_column(Text)
    help_intro: Mapped[str | None] = mapped_column(Text)
    certificate_headline: Mapped[str | None] = mapped_column(Text)
    share_text: Mapped[str | None] = mapped_column(Text)
    seo_title: Mapped[str | None] = mapped_column(Text)
    seo_description: Mapped[str | None] = mapped_column(Text)


class WorkshopPoint(Base):
    __tablename__ = "workshop_points"
    __table_args__ = (
        UniqueConstraint("workshop_id", "kind", "position"),
        CheckConstraint(
            "(kind = 'why' AND position BETWEEN 1 AND 3) "
            "OR (kind = 'help' AND position BETWEEN 1 AND 3) "
            "OR (kind = 'gain' AND position BETWEEN 1 AND 4)",
            name="kind_position",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    workshop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workshops.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    kicker: Mapped[str | None] = mapped_column(Text)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    body: Mapped[str | None] = mapped_column(Text)
    footnote: Mapped[str | None] = mapped_column(Text)


class WorkshopSession(Base):
    __tablename__ = "workshop_sessions"
    __table_args__ = (UniqueConstraint("workshop_id", "position"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    workshop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workshops.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    starts_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_minutes: Mapped[int | None] = mapped_column(Integer)
    prerequisite: Mapped[str | None] = mapped_column(Text)
    icon: Mapped[str | None] = mapped_column(Text)
    hidden: Mapped[bool] = mapped_column(nullable=False, server_default=text("false"))


class SessionBullet(Base):
    __tablename__ = "session_bullets"
    __table_args__ = (
        UniqueConstraint("session_id", "position"),
        CheckConstraint("position BETWEEN 1 AND 6", name="position"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("workshop_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)


class CoverItem(Base):
    __tablename__ = "cover_items"
    __table_args__ = (
        UniqueConstraint("workshop_id", "position"),
        CheckConstraint("char_length(text) <= 300", name="text_length"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    workshop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workshops.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)


class FaqItem(Base):
    __tablename__ = "faq_items"
    __table_args__ = (UniqueConstraint("workshop_id", "position"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    workshop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workshops.id", ondelete="CASCADE"), nullable=False
    )
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    hidden: Mapped[bool] = mapped_column(nullable=False, server_default=text("false"))


class ContentRevision(Base):
    __tablename__ = "content_revisions"
    __table_args__ = (UniqueConstraint("workshop_id", "version"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    workshop_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("workshops.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    author_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    published: Mapped[bool] = mapped_column(nullable=False, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class HostRevision(Base):
    __tablename__ = "host_revisions"
    __table_args__ = (UniqueConstraint("host_id", "version"),)

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()")
    )
    host_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("hosts.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    author_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
