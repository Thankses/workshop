import hashlib
import hmac
import logging
import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.accounts import now
from app.auth.deps import CurrentUser, require_user
from app.auth.rate_limit import allow_registration
from app.auth.values import normalize_email, normalize_phone
from app.catalog.format import early_is_open
from app.config import get_settings
from app.db import get_db
from app.http import fail
from app.jobs.seat_reserved import queue_seat_reserved
from app.models import (
    Order,
    Registration,
    SeatHold,
    TermsAcceptance,
    TestimonialConsent,
    Workshop,
)
from app.net import client_ip
from app.payments.confirm import confirm_captured_payment
from app.payments.razorpay import (
    RazorpayError,
    RazorpayTimeout,
    captured_at,
    create_order,
    fetch_payment,
)

router = APIRouter()
logger = logging.getLogger("thankses.checkout")


async def current(request: Request, db: AsyncSession = Depends(get_db)) -> CurrentUser:
    return await require_user(request, db)


class RegistrationIn(BaseModel):
    slug: str = Field(min_length=1, max_length=40)
    plan: str = Field(default="standard", max_length=16)
    name: str = Field(default="", max_length=120)
    email: str = Field(default="", max_length=320)
    phone: str = Field(default="", max_length=32)
    feature: bool = False


class VerifyIn(BaseModel):
    registration_id: str = Field(min_length=1, max_length=36)
    razorpay_order_id: str = Field(min_length=1, max_length=40)
    razorpay_payment_id: str = Field(min_length=1, max_length=40)
    razorpay_signature: str = Field(min_length=1, max_length=128)


def _checkout(registration: Registration, order: Order, key_id: str) -> dict[str, object]:
    return {
        "registration_id": str(registration.id),
        "order_id": order.razorpay_order_id,
        "amount": registration.amount_paise,
        "currency": "INR",
        "key_id": key_id,
        "already_registered": registration.status == "paid",
    }


async def _held(db: AsyncSession, workshop_id: uuid.UUID) -> int:
    moment = now()
    paid = await db.scalar(
        select(func.count())
        .select_from(Registration)
        .where(Registration.workshop_id == workshop_id, Registration.status == "paid")
    )
    holds = await db.scalar(
        select(func.count())
        .select_from(SeatHold)
        .where(
            SeatHold.workshop_id == workshop_id,
            SeatHold.state == "held",
            SeatHold.expires_at > moment,
        )
    )
    return int(paid or 0) + int(holds or 0)


async def _open_registration(
    db: AsyncSession,
    user_id: uuid.UUID,
    workshop_id: uuid.UUID,
) -> Registration | None:
    return await db.scalar(
        select(Registration).where(
            Registration.user_id == user_id,
            Registration.workshop_id == workshop_id,
            Registration.status.in_(("pending", "paid")),
        )
    )


async def _sync_consent(
    db: AsyncSession,
    registration: Registration,
    plan: str,
    feature: bool,
    ip: str,
) -> None:
    consent = await db.get(TestimonialConsent, registration.id)
    if plan == "early" and feature:
        if consent is None:
            db.add(
                TestimonialConsent(
                    registration_id=registration.id,
                    consented_at=now(),
                    ip=ip,
                )
            )
        else:
            consent.consented_at = now()
            consent.withdrawn_at = None
            consent.ip = ip
        return
    if consent is not None and consent.withdrawn_at is None:
        consent.withdrawn_at = now()


async def _release(db: AsyncSession, registration_id: uuid.UUID) -> None:
    seed = await db.get(Registration, registration_id)
    if seed is None or seed.status != "pending":
        return
    await db.scalar(select(Workshop).where(Workshop.id == seed.workshop_id).with_for_update())
    registration = await db.scalar(
        select(Registration).where(Registration.id == registration_id).with_for_update()
    )
    if registration is None or registration.status != "pending":
        return
    registration.status = "expired"
    hold = await db.scalar(select(SeatHold).where(SeatHold.registration_id == registration.id))
    if hold is not None and hold.state == "held":
        hold.state = "expired"


def _hold_live(hold: SeatHold | None) -> bool:
    if hold is None or hold.state != "held":
        return False
    expires = hold.expires_at
    moment = now()
    if expires.tzinfo is None and moment.tzinfo is not None:
        expires = expires.replace(tzinfo=moment.tzinfo)
    elif moment.tzinfo is None and expires.tzinfo is not None:
        moment = moment.replace(tzinfo=expires.tzinfo)
    return expires > moment


async def _next_receipt(db: AsyncSession) -> str:
    value = await db.scalar(text("SELECT 'THX-RCT-' || nextval('receipt_code_seq')::text"))
    if not isinstance(value, str) or not value:
        fail(503, "not_ready", "Payment checkout could not be started")
    return value


async def _abandon(db: AsyncSession, registration_id: uuid.UUID) -> None:
    try:
        await _release(db, registration_id)
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        logger.exception("seat hold could not be released")


async def _attach_razorpay_order(
    db: AsyncSession,
    order_id: uuid.UUID,
    razorpay_order_id: str,
    amount: int,
) -> Order | None:
    order = await db.scalar(select(Order).where(Order.id == order_id).with_for_update())
    if order is None:
        return None
    order.amount_paise = amount
    if not order.razorpay_order_id:
        order.razorpay_order_id = razorpay_order_id
    return order


@router.post("/registrations")
async def start_registration(
    body: RegistrationIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, object]:
    settings = get_settings()
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        fail(503, "not_ready", "Payment checkout is not configured")
    ip = client_ip(request, settings)
    await allow_registration(request.app.state.redis, str(user.id), ip)
    name = body.name.strip()
    if not name:
        fail(400, "validation_error", "Add your name")
    try:
        email = normalize_email(user.email)
    except ValueError:
        fail(400, "validation_error", "Sign in with a valid email")
    try:
        phone = normalize_phone(body.phone)
    except ValueError:
        fail(400, "validation_error", "Enter a valid phone")
    if phone is None:
        fail(400, "validation_error", "Enter a valid phone")
    plan = body.plan if body.plan in {"early", "standard"} else "standard"
    workshop = await db.scalar(
        select(Workshop)
        .where(Workshop.slug == body.slug.strip(), Workshop.status == "published")
        .with_for_update()
    )
    if workshop is None:
        fail(404, "not_found", "This workshop is not live")
    if plan == "early" and not early_is_open(workshop.early_bird_ends_at, now()):
        fail(400, "validation_error", "Early bird has ended")
    amount = workshop.early_paise if plan == "early" else workshop.standard_paise
    existing = await _open_registration(db, user.id, workshop.id)
    if existing is not None and existing.status == "paid":
        order = await db.scalar(select(Order).where(Order.registration_id == existing.id))
        if order is None:
            fail(409, "conflict", "This registration is already confirmed")
        return _checkout(existing, order, settings.razorpay_key_id)

    reuse: Registration | None = None
    if existing is not None:
        hold = await db.scalar(select(SeatHold).where(SeatHold.registration_id == existing.id))
        order = await db.scalar(select(Order).where(Order.registration_id == existing.id))
        live = _hold_live(hold)
        if live and order is not None:
            existing.attendee_name = name
            existing.email = email
            existing.phone_e164 = phone
            existing.plan = plan
            existing.amount_paise = amount
            await _sync_consent(db, existing, plan, body.feature, ip)
            amount_changed = order.amount_paise != amount
            if amount_changed:
                order.amount_paise = amount
                order.razorpay_order_id = None
            await db.commit()
            if order.razorpay_order_id:
                return _checkout(existing, order, settings.razorpay_key_id)
            reuse = existing
        else:
            existing.status = "expired"
            if hold is not None and hold.state == "held":
                hold.state = "expired"
            await db.flush()

    if reuse is None:
        if await _held(db, workshop.id) >= workshop.seats:
            fail(409, "sold_out", "This workshop is full")
        try:
            registration = Registration(
                user_id=user.id,
                workshop_id=workshop.id,
                plan=plan,
                amount_paise=amount,
                status="pending",
                attendee_name=name,
                email=email,
                phone_e164=phone,
            )
            db.add(registration)
            await db.flush()
            db.add(
                SeatHold(
                    registration_id=registration.id,
                    workshop_id=workshop.id,
                    expires_at=now() + timedelta(minutes=settings.seat_hold_minutes),
                    state="held",
                )
            )
            order = Order(
                purpose="registration",
                registration_id=registration.id,
                amount_paise=amount,
                status="created",
                receipt=await _next_receipt(db),
            )
            db.add(order)
            if workshop.terms_version_id is not None:
                db.add(
                    TermsAcceptance(
                        registration_id=registration.id,
                        version_id=workshop.terms_version_id,
                        ip=ip,
                    )
                )
            await _sync_consent(db, registration, plan, body.feature, ip)
            await db.flush()
            await db.commit()
            reuse = registration
        except IntegrityError:
            await db.rollback()
            existing = await _open_registration(db, user.id, workshop.id)
            if existing is not None and existing.status == "paid":
                paid_order = await db.scalar(
                    select(Order).where(Order.registration_id == existing.id)
                )
                if paid_order is None:
                    fail(409, "conflict", "This registration is already confirmed")
                return _checkout(existing, paid_order, settings.razorpay_key_id)
            if existing is not None:
                fail(409, "conflict", "A checkout is already in progress")
            logger.exception("registration did not pass database checks")
            fail(503, "not_ready", "Payment checkout could not be started")
        except SQLAlchemyError:
            await db.rollback()
            logger.exception("registration could not be saved")
            fail(503, "not_ready", "Payment checkout could not be started")
    else:
        order = await db.scalar(select(Order).where(Order.registration_id == reuse.id))
        if order is None:
            fail(409, "conflict", "This registration is already confirmed")

    if not order.receipt:
        await _abandon(db, reuse.id)
        fail(503, "not_ready", "Payment checkout could not be started")
    try:
        razorpay_order_id = await create_order(settings, order.receipt, amount, str(reuse.id))
    except RazorpayTimeout:
        await _abandon(db, reuse.id)
        fail(503, "not_ready", "Payment checkout could not be reached")
    except RazorpayError:
        await _abandon(db, reuse.id)
        fail(503, "not_ready", "Payment checkout could not be reached")

    try:
        saved = await _attach_razorpay_order(db, order.id, razorpay_order_id, amount)
        if saved is None or not saved.razorpay_order_id:
            await _abandon(db, reuse.id)
            fail(503, "not_ready", "Payment checkout could not be started")
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        logger.exception("razorpay order could not be saved")
        await _abandon(db, reuse.id)
        fail(503, "not_ready", "Payment checkout could not be started")
    return _checkout(reuse, saved, settings.razorpay_key_id)


@router.post("/payments/verify")
async def verify_payment(
    body: VerifyIn,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(current),
) -> dict[str, str]:
    settings = get_settings()
    if not settings.razorpay_key_secret:
        fail(503, "not_ready", "Payment checkout is not configured")
    try:
        registration_id = uuid.UUID(body.registration_id)
    except ValueError:
        fail(404, "not_found", "Registration not found")
    registration = await db.get(Registration, registration_id)
    if registration is None or registration.user_id != user.id:
        fail(404, "not_found", "Registration not found")
    order = await db.scalar(select(Order).where(Order.registration_id == registration.id))
    if order is None or order.razorpay_order_id != body.razorpay_order_id:
        fail(400, "validation_error", "That payment could not be verified")
    if registration.status == "paid":
        return {"registration_id": str(registration.id)}
    signed = f"{body.razorpay_order_id}|{body.razorpay_payment_id}".encode()
    expected = hmac.new(settings.razorpay_key_secret.encode(), signed, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected.encode(), body.razorpay_signature.encode()):
        fail(400, "validation_error", "That payment could not be verified")
    payment = await fetch_payment(settings, body.razorpay_payment_id)
    if payment is None:
        fail(503, "not_ready", "Payment checkout could not be reached")
    status = payment.get("status")
    order_id = payment.get("order_id")
    amount = payment.get("amount")
    currency = payment.get("currency")
    if status != "captured":
        return {"registration_id": str(registration.id), "status": "pending"}
    if order_id != body.razorpay_order_id or amount != order.amount_paise or currency != "INR":
        fail(400, "validation_error", "That payment could not be verified")
    result = await confirm_captured_payment(
        db,
        razorpay_order_id=body.razorpay_order_id,
        razorpay_payment_id=body.razorpay_payment_id,
        amount_paise=int(amount),
        currency="INR",
        captured_at=captured_at(payment),
    )
    await db.commit()
    if result.registration_id is None:
        fail(400, "validation_error", "That payment could not be verified")
    if result.outcome == "paid":
        await queue_seat_reserved(request.app.state.redis, db, result.registration_id)
    if result.outcome == "refund_due":
        return {"registration_id": str(result.registration_id), "status": "refund_due"}
    return {"registration_id": str(result.registration_id)}
