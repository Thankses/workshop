import asyncio
import hashlib
import hmac
import json
import time
import uuid
from collections.abc import AsyncIterator, Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
import pytest
from app.auth.firebase import InvalidTokenError, VerifiedIdentity
from app.config import get_settings
from app.db import session_maker
from app.main import create_app
from app.models import (
    AuditLog,
    Host,
    HostLedger,
    Order,
    Pass,
    Payment,
    Registration,
    SeatHold,
    Session,
    TermsAcceptance,
    User,
    UserRole,
    WebhookEvent,
    Workshop,
)
from app.payments.confirm import confirm_captured_payment
from app.payments.razorpay import RazorpayTimeout
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

SECRET = "test_webhook_secret"
KEY_SECRET = "test_key_secret"
START = datetime(2027, 6, 14, 4, 30, tzinfo=UTC)
EARLY_END = datetime(2027, 6, 10, 18, 29, 59, tzinfo=UTC)


def _identity(uid: str, email: str) -> VerifiedIdentity:
    return VerifiedIdentity(uid=uid, email=email, name="Rohan Kulkarni")


def _csrf(client: TestClient) -> dict[str, str]:
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return {"X-CSRF-Token": response.json()["csrf_token"]}


def _sign_in(client: TestClient, token: str) -> dict[str, object]:
    response = client.post(
        "/api/v1/auth/session",
        json={"id_token": token},
        headers=_csrf(client),
    )
    assert response.status_code == 200, response.text
    user = response.json()["user"]
    assert isinstance(user, dict)
    return user


def _verify_signature(order_id: str, payment_id: str) -> str:
    signed = f"{order_id}|{payment_id}".encode()
    return hmac.new(KEY_SECRET.encode(), signed, hashlib.sha256).hexdigest()


def _webhook_headers(body: bytes, event_id: str) -> dict[str, str]:
    signature = hmac.new(SECRET.encode(), body, hashlib.sha256).hexdigest()
    return {
        "X-Razorpay-Signature": signature,
        "X-Razorpay-Event-Id": event_id,
        "Content-Type": "application/json",
    }


def _captured_body(
    order_id: str,
    payment_id: str,
    *,
    event: str = "payment.captured",
    amount: int = 24900,
    created_at: int | None = None,
    status: str = "captured",
) -> bytes:
    payload = {
        "event": event,
        "payload": {
            "payment": {
                "entity": {
                    "id": payment_id,
                    "order_id": order_id,
                    "amount": amount,
                    "currency": "INR",
                    "status": status,
                    "email": "should-not-be-stored@example.com",
                    "contact": "+919999999999",
                    "created_at": created_at or int(time.time()),
                }
            }
        },
    }
    return json.dumps(payload, separators=(",", ":")).encode()


@pytest.fixture
def payment_env(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("RAZORPAY_KEY_ID", "rzp_test_key")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", KEY_SECRET)
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", SECRET)
    get_settings.cache_clear()
    settings = get_settings()
    settings.razorpay_key_id = "rzp_test_key"
    settings.razorpay_key_secret = KEY_SECRET
    settings.razorpay_webhook_secret = SECRET
    yield
    get_settings.cache_clear()


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, payment_env: None) -> Iterator[TestClient]:
    identities: dict[str, VerifiedIdentity] = {}

    def fake(token: str) -> VerifiedIdentity:
        try:
            return identities[token]
        except KeyError as exc:
            raise InvalidTokenError from exc

    async def allow(*_args: object, **_kwargs: object) -> None:
        return None

    monkeypatch.setattr("app.auth.firebase.identity_from_token", fake)
    monkeypatch.setattr("app.routers.checkout.allow_registration", allow)
    app = create_app()
    app.state.checkout_identities = identities
    with TestClient(app) as test_client:
        test_client.identities = identities  # type: ignore[attr-defined]
        yield test_client


@pytest.fixture
async def db() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
    factory = session_maker(engine)
    try:
        yield factory
    finally:
        await engine.dispose()


async def _insert_workshop(
    session: AsyncSession,
    *,
    seats: int = 10,
    early_ends: datetime = EARLY_END,
    slug: str | None = None,
) -> tuple[User, Workshop]:
    user = User(
        firebase_uid=f"uid-{uuid.uuid4().hex}",
        email=f"host-{uuid.uuid4().hex[:10]}@example.com",
        name="Host",
        phone_e164="+919000000001",
    )
    session.add(user)
    await session.flush()
    session.add(UserRole(user_id=user.id, role="host"))
    host = Host(
        user_id=user.id,
        name="Host",
        headline="Host",
        email=f"host-{uuid.uuid4().hex[:10]}@example.com",
        phone_e164="+919000000001",
        slug=f"h-{uuid.uuid4().hex[:12]}",
        added_by="admin",
    )
    session.add(host)
    await session.flush()
    workshop = Workshop(
        host_id=host.id,
        slug=slug or f"ws-{uuid.uuid4().hex[:12]}",
        status="published",
        created_by="admin",
        title="Checkout tests",
        starts_at=START,
        ends_at=START + timedelta(hours=3),
        seats=seats,
        mode="online",
        language="English",
        standard_paise=24900,
        early_paise=19900,
        early_bird_ends_at=early_ends,
    )
    session.add(workshop)
    await session.flush()
    return user, workshop


async def _pending(
    session: AsyncSession,
    workshop: Workshop,
    user: User,
    *,
    plan: str = "standard",
    amount: int = 24900,
    order_id: str,
    expires_at: datetime | None = None,
    hold_state: str = "held",
) -> tuple[Registration, Order]:
    registration = Registration(
        user_id=user.id,
        workshop_id=workshop.id,
        plan=plan,
        amount_paise=amount,
        status="pending",
        attendee_name="Rohan Kulkarni",
        email=user.email,
        phone_e164="+919876543210",
    )
    session.add(registration)
    await session.flush()
    session.add(
        SeatHold(
            registration_id=registration.id,
            workshop_id=workshop.id,
            expires_at=expires_at or datetime.now(UTC) + timedelta(minutes=10),
            state=hold_state,
        )
    )
    order = Order(
        purpose="registration",
        registration_id=registration.id,
        razorpay_order_id=order_id,
        amount_paise=amount,
        status="created",
    )
    session.add(order)
    await session.flush()
    return registration, order


async def _cleanup(session: AsyncSession, workshop_id: uuid.UUID) -> None:
    registrations = (
        await session.scalars(select(Registration.id).where(Registration.workshop_id == workshop_id))
    ).all()
    if registrations:
        orders = (
            await session.scalars(select(Order.id).where(Order.registration_id.in_(registrations)))
        ).all()
        if orders:
            payments = (
                await session.scalars(select(Payment.id).where(Payment.order_id.in_(orders)))
            ).all()
            if payments:
                await session.execute(delete(HostLedger).where(HostLedger.payment_id.in_(payments)))
                await session.execute(delete(Payment).where(Payment.id.in_(payments)))
            await session.execute(delete(Order).where(Order.id.in_(orders)))
        user_ids = (
            await session.scalars(select(Registration.user_id).where(Registration.id.in_(registrations)))
        ).all()
        from app.models.commerce import TestimonialConsent as ConsentRow

        await session.execute(delete(ConsentRow).where(ConsentRow.registration_id.in_(registrations)))
        await session.execute(delete(TermsAcceptance).where(TermsAcceptance.registration_id.in_(registrations)))
        await session.execute(delete(Pass).where(Pass.registration_id.in_(registrations)))
        await session.execute(delete(SeatHold).where(SeatHold.registration_id.in_(registrations)))
        await session.execute(delete(Registration).where(Registration.id.in_(registrations)))
        for user_id in set(user_ids):
            await session.execute(delete(AuditLog).where(AuditLog.actor_id == user_id))
            await session.execute(delete(Session).where(Session.user_id == user_id))
            await session.execute(delete(UserRole).where(UserRole.user_id == user_id))
            user = await session.get(User, user_id)
            if user is not None:
                await session.delete(user)
    workshop = await session.get(Workshop, workshop_id)
    if workshop is not None:
        host_id = workshop.host_id
        await session.delete(workshop)
        host = await session.get(Host, host_id)
        if host is not None:
            user_id = host.user_id
            await session.delete(host)
            if user_id is not None:
                await session.execute(delete(AuditLog).where(AuditLog.actor_id == user_id))
                await session.execute(delete(Session).where(Session.user_id == user_id))
                await session.execute(delete(UserRole).where(UserRole.user_id == user_id))
                user = await session.get(User, user_id)
                if user is not None:
                    await session.delete(user)
    await session.commit()


def test_webhook_rejects_bad_signature(client: TestClient) -> None:
    body = _captured_body("order_x", "pay_x")
    response = client.post(
        "/api/v1/webhooks/razorpay",
        content=body,
        headers={
            "X-Razorpay-Signature": "0" * 64,
            "X-Razorpay-Event-Id": f"evt-{uuid.uuid4().hex}",
            "Content-Type": "application/json",
        },
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


def test_webhook_skips_csrf(client: TestClient) -> None:
    body = _captured_body("order_unknown", "pay_unknown")
    event_id = f"evt-{uuid.uuid4().hex}"
    response = client.post(
        "/api/v1/webhooks/razorpay",
        content=body,
        headers=_webhook_headers(body, event_id),
    )
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unknown_event_is_ok(client: TestClient) -> None:
    body = json.dumps({"event": "invoice.paid", "payload": {}}).encode()
    response = client.post(
        "/api/v1/webhooks/razorpay",
        content=body,
        headers=_webhook_headers(body, f"evt-{uuid.uuid4().hex}"),
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_unknown_order_is_logged_ok(client: TestClient, db: async_sessionmaker[AsyncSession]) -> None:
    body = _captured_body("order_missing", "pay_missing")
    event_id = f"evt-{uuid.uuid4().hex}"
    response = client.post(
        "/api/v1/webhooks/razorpay",
        content=body,
        headers=_webhook_headers(body, event_id),
    )
    assert response.status_code == 200
    async with db() as session:
        stored = await session.scalar(
            select(WebhookEvent).where(WebhookEvent.provider == "razorpay", WebhookEvent.event_id == event_id)
        )
        assert stored is not None
        assert "should-not-be-stored" not in json.dumps(stored.payload)
        await session.execute(delete(WebhookEvent).where(WebhookEvent.event_id == event_id))
        await session.commit()


def test_webhook_without_secret_is_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", "")
    get_settings.cache_clear()
    settings = get_settings()
    settings.razorpay_webhook_secret = ""
    identities: dict[str, VerifiedIdentity] = {}

    def fake(token: str) -> VerifiedIdentity:
        raise InvalidTokenError

    monkeypatch.setattr("app.auth.firebase.identity_from_token", fake)
    with TestClient(create_app()) as client:
        body = _captured_body("order_x", "pay_x")
        response = client.post(
            "/api/v1/webhooks/razorpay",
            content=body,
            headers=_webhook_headers(body, "evt-1"),
        )
        assert response.status_code == 503
    get_settings.cache_clear()
    del identities


@pytest.mark.asyncio
async def test_duplicate_webhook_event_is_idempotent(
    client: TestClient,
    db: async_sessionmaker[AsyncSession],
) -> None:
    async with db() as session:
        _host_user, workshop = await _insert_workshop(session)
        attendee = User(
            firebase_uid=f"uid-{uuid.uuid4().hex}",
            email=f"a-{uuid.uuid4().hex[:10]}@example.com",
            name="Rohan Kulkarni",
        )
        session.add(attendee)
        await session.flush()
        order_id = f"order_{uuid.uuid4().hex[:10]}"
        payment_id = f"pay_{uuid.uuid4().hex[:10]}"
        registration, _order = await _pending(session, workshop, attendee, order_id=order_id)
        await session.commit()
        workshop_id = workshop.id
        registration_id = registration.id
    body = _captured_body(order_id, payment_id)
    event_id = f"evt-{uuid.uuid4().hex}"
    headers = _webhook_headers(body, event_id)
    first = client.post("/api/v1/webhooks/razorpay", content=body, headers=headers)
    second = client.post("/api/v1/webhooks/razorpay", content=body, headers=headers)
    assert first.status_code == 200
    assert second.status_code == 200
    async with db() as session:
        payments = (
            await session.scalars(select(Payment).where(Payment.razorpay_payment_id == payment_id))
        ).all()
        passes = (
            await session.scalars(select(Pass).where(Pass.registration_id == registration_id))
        ).all()
        events = (
            await session.scalars(
                select(WebhookEvent).where(WebhookEvent.provider == "razorpay", WebhookEvent.event_id == event_id)
            )
        ).all()
        assert len(payments) == 1
        assert len(passes) == 1
        assert len(events) == 1
        await session.execute(delete(WebhookEvent).where(WebhookEvent.event_id == event_id))
        await _cleanup(session, workshop_id)


@pytest.mark.asyncio
async def test_out_of_order_failed_then_captured(
    client: TestClient,
    db: async_sessionmaker[AsyncSession],
) -> None:
    async with db() as session:
        _, workshop = await _insert_workshop(session)
        attendee = User(
            firebase_uid=f"uid-{uuid.uuid4().hex}",
            email=f"a-{uuid.uuid4().hex[:10]}@example.com",
            name="Rohan",
        )
        session.add(attendee)
        await session.flush()
        order_id = f"order_{uuid.uuid4().hex[:10]}"
        payment_id = f"pay_{uuid.uuid4().hex[:10]}"
        registration, _order = await _pending(session, workshop, attendee, order_id=order_id)
        await session.commit()
        workshop_id = workshop.id
        registration_id = registration.id
    failed = json.dumps({"event": "payment.failed", "payload": {"payment": {"entity": {"id": payment_id}}}}).encode()
    captured = _captured_body(order_id, payment_id)
    assert (
        client.post(
            "/api/v1/webhooks/razorpay",
            content=failed,
            headers=_webhook_headers(failed, f"evt-fail-{uuid.uuid4().hex}"),
        ).status_code
        == 200
    )
    assert (
        client.post(
            "/api/v1/webhooks/razorpay",
            content=captured,
            headers=_webhook_headers(captured, f"evt-cap-{uuid.uuid4().hex}"),
        ).status_code
        == 200
    )
    async with db() as session:
        row = await session.get(Registration, registration_id)
        assert row is not None
        assert row.status == "paid"
        paid_again = _captured_body(order_id, payment_id)
        failed_again = failed
        client.post(
            "/api/v1/webhooks/razorpay",
            content=failed_again,
            headers=_webhook_headers(failed_again, f"evt-fail2-{uuid.uuid4().hex}"),
        )
        row = await session.get(Registration, registration_id)
        assert row is not None
        await session.refresh(row)
        assert row.status == "paid"
        await session.execute(delete(WebhookEvent).where(WebhookEvent.event_id.like("evt-fail%")))
        await session.execute(delete(WebhookEvent).where(WebhookEvent.event_id.like("evt-cap%")))
        await _cleanup(session, workshop_id)
        del paid_again


@pytest.mark.asyncio
async def test_expired_hold_with_free_seat_still_confirms(db: async_sessionmaker[AsyncSession]) -> None:
    async with db() as session:
        _, workshop = await _insert_workshop(session, seats=2)
        attendee = User(
            firebase_uid=f"uid-{uuid.uuid4().hex}",
            email=f"a-{uuid.uuid4().hex[:10]}@example.com",
            name="Rohan",
        )
        session.add(attendee)
        await session.flush()
        order_id = f"order_{uuid.uuid4().hex[:10]}"
        payment_id = f"pay_{uuid.uuid4().hex[:10]}"
        captured = datetime.now(UTC) - timedelta(minutes=1)
        registration, _order = await _pending(
            session,
            workshop,
            attendee,
            order_id=order_id,
            expires_at=datetime.now(UTC) - timedelta(minutes=5),
            hold_state="held",
        )
        await session.commit()
        result = await confirm_captured_payment(
            session,
            razorpay_order_id=order_id,
            razorpay_payment_id=payment_id,
            amount_paise=24900,
            currency="INR",
            captured_at=captured,
        )
        await session.commit()
        assert result.outcome == "paid"
        pass_row = await session.scalar(select(Pass).where(Pass.registration_id == registration.id))
        ledger = await session.scalar(select(HostLedger).where(HostLedger.host_id == workshop.host_id))
        assert pass_row is not None
        assert ledger is not None
        await _cleanup(session, workshop.id)


@pytest.mark.asyncio
async def test_expired_hold_with_full_workshop_flags_refund(db: async_sessionmaker[AsyncSession]) -> None:
    async with db() as session:
        _, workshop = await _insert_workshop(session, seats=1)
        winner = User(
            firebase_uid=f"uid-{uuid.uuid4().hex}",
            email=f"w-{uuid.uuid4().hex[:10]}@example.com",
            name="Winner",
        )
        late = User(
            firebase_uid=f"uid-{uuid.uuid4().hex}",
            email=f"l-{uuid.uuid4().hex[:10]}@example.com",
            name="Late",
        )
        session.add_all([winner, late])
        await session.flush()
        paid = Registration(
            user_id=winner.id,
            workshop_id=workshop.id,
            plan="standard",
            amount_paise=24900,
            status="paid",
            attendee_name="Winner",
            email=winner.email,
            phone_e164="+919876543211",
            seat_number=1,
        )
        session.add(paid)
        await session.flush()
        order_id = f"order_{uuid.uuid4().hex[:10]}"
        payment_id = f"pay_{uuid.uuid4().hex[:10]}"
        late_reg, _order = await _pending(
            session,
            workshop,
            late,
            order_id=order_id,
            expires_at=datetime.now(UTC) - timedelta(minutes=5),
        )
        await session.commit()
        result = await confirm_captured_payment(
            session,
            razorpay_order_id=order_id,
            razorpay_payment_id=payment_id,
            amount_paise=24900,
            currency="INR",
            captured_at=datetime.now(UTC),
        )
        await session.commit()
        assert result.outcome == "refund_due"
        row = await session.get(Registration, late_reg.id)
        assert row is not None
        assert row.status == "refund_due"
        assert await session.scalar(select(Pass).where(Pass.registration_id == late_reg.id)) is None
        payment = await session.scalar(select(Payment).where(Payment.razorpay_payment_id == payment_id))
        assert payment is not None
        assert payment.status == "refund_due"
        await _cleanup(session, workshop.id)


@pytest.mark.asyncio
async def test_expired_early_bird_flags_refund(db: async_sessionmaker[AsyncSession]) -> None:
    ended = datetime.now(UTC) - timedelta(days=1)
    async with db() as session:
        _, workshop = await _insert_workshop(session, early_ends=ended)
        attendee = User(
            firebase_uid=f"uid-{uuid.uuid4().hex}",
            email=f"a-{uuid.uuid4().hex[:10]}@example.com",
            name="Rohan",
        )
        session.add(attendee)
        await session.flush()
        order_id = f"order_{uuid.uuid4().hex[:10]}"
        payment_id = f"pay_{uuid.uuid4().hex[:10]}"
        registration, _order = await _pending(
            session,
            workshop,
            attendee,
            plan="early",
            amount=19900,
            order_id=order_id,
            expires_at=datetime.now(UTC) - timedelta(minutes=5),
        )
        await session.commit()
        result = await confirm_captured_payment(
            session,
            razorpay_order_id=order_id,
            razorpay_payment_id=payment_id,
            amount_paise=19900,
            currency="INR",
            captured_at=datetime.now(UTC),
        )
        await session.commit()
        assert result.outcome == "refund_due"
        row = await session.get(Registration, registration.id)
        assert row is not None
        assert row.status == "refund_due"
        assert await session.scalar(select(Pass).where(Pass.registration_id == registration.id)) is None
        await _cleanup(session, workshop.id)


@pytest.mark.asyncio
async def test_late_webhook_uses_payment_timestamp(db: async_sessionmaker[AsyncSession]) -> None:
    now = datetime.now(UTC)
    async with db() as session:
        _, workshop = await _insert_workshop(session, seats=1)
        attendee = User(
            firebase_uid=f"uid-{uuid.uuid4().hex}",
            email=f"a-{uuid.uuid4().hex[:10]}@example.com",
            name="Rohan",
        )
        session.add(attendee)
        await session.flush()
        order_id = f"order_{uuid.uuid4().hex[:10]}"
        payment_id = f"pay_{uuid.uuid4().hex[:10]}"
        registration, _order = await _pending(
            session,
            workshop,
            attendee,
            order_id=order_id,
            expires_at=now - timedelta(minutes=2),
        )
        await session.commit()
        result = await confirm_captured_payment(
            session,
            razorpay_order_id=order_id,
            razorpay_payment_id=payment_id,
            amount_paise=24900,
            currency="INR",
            captured_at=now - timedelta(minutes=5),
        )
        await session.commit()
        assert result.outcome == "paid"
        row = await session.get(Registration, registration.id)
        assert row is not None
        assert row.status == "paid"
        await _cleanup(session, workshop.id)


@pytest.mark.asyncio
async def test_two_payments_on_one_order_flags_the_second(db: async_sessionmaker[AsyncSession]) -> None:
    async with db() as session:
        _, workshop = await _insert_workshop(session)
        attendee = User(
            firebase_uid=f"uid-{uuid.uuid4().hex}",
            email=f"a-{uuid.uuid4().hex[:10]}@example.com",
            name="Rohan",
        )
        session.add(attendee)
        await session.flush()
        order_id = f"order_{uuid.uuid4().hex[:10]}"
        first_id = f"pay_{uuid.uuid4().hex[:10]}"
        second_id = f"pay_{uuid.uuid4().hex[:10]}"
        registration, _order = await _pending(session, workshop, attendee, order_id=order_id)
        await session.commit()
        first = await confirm_captured_payment(
            session,
            razorpay_order_id=order_id,
            razorpay_payment_id=first_id,
            amount_paise=24900,
            currency="INR",
            captured_at=datetime.now(UTC),
        )
        await session.commit()
        second = await confirm_captured_payment(
            session,
            razorpay_order_id=order_id,
            razorpay_payment_id=second_id,
            amount_paise=24900,
            currency="INR",
            captured_at=datetime.now(UTC),
        )
        await session.commit()
        assert first.outcome == "paid"
        assert second.outcome == "extra_payment"
        payments = (
            await session.scalars(select(Payment).where(Payment.order_id == _order.id).order_by(Payment.created_at))
        ).all()
        assert [row.status for row in payments] == ["captured", "refund_due"]
        passes = (await session.scalars(select(Pass).where(Pass.registration_id == registration.id))).all()
        ledgers = (await session.scalars(select(HostLedger).where(HostLedger.host_id == workshop.host_id))).all()
        assert len(passes) == 1
        assert len(ledgers) == 1
        row = await session.get(Registration, registration.id)
        assert row is not None
        assert row.status == "paid"
        await _cleanup(session, workshop.id)


@pytest.mark.asyncio
async def test_concurrent_verify_and_webhook_create_one_pass(db: async_sessionmaker[AsyncSession]) -> None:
    async with db() as session:
        _, workshop = await _insert_workshop(session)
        attendee = User(
            firebase_uid=f"uid-{uuid.uuid4().hex}",
            email=f"a-{uuid.uuid4().hex[:10]}@example.com",
            name="Rohan",
        )
        session.add(attendee)
        await session.flush()
        order_id = f"order_{uuid.uuid4().hex[:10]}"
        payment_id = f"pay_{uuid.uuid4().hex[:10]}"
        registration, _order = await _pending(session, workshop, attendee, order_id=order_id)
        await session.commit()
        registration_id = registration.id
        workshop_id = workshop.id

    async def run() -> str:
        engine = create_async_engine(get_settings().database_url, pool_pre_ping=True)
        factory = session_maker(engine)
        try:
            async with factory() as session:
                result = await confirm_captured_payment(
                    session,
                    razorpay_order_id=order_id,
                    razorpay_payment_id=payment_id,
                    amount_paise=24900,
                    currency="INR",
                    captured_at=datetime.now(UTC),
                )
                await session.commit()
                return result.outcome
        finally:
            await engine.dispose()

    outcomes = await asyncio.gather(run(), run())
    assert set(outcomes) <= {"paid", "duplicate"}
    assert "paid" in outcomes
    async with db() as session:
        payment_count = await session.scalar(
            select(func.count()).select_from(Payment).where(Payment.razorpay_payment_id == payment_id)
        )
        pass_count = await session.scalar(
            select(func.count()).select_from(Pass).where(Pass.registration_id == registration_id)
        )
        assert int(payment_count or 0) == 1
        assert int(pass_count or 0) == 1
        await _cleanup(session, workshop_id)


def test_razorpay_timeout_releases_hold(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def boom(*_args: object, **_kwargs: object) -> str:
        raise RazorpayTimeout

    monkeypatch.setattr("app.routers.checkout.create_order", boom)
    token = f"token-{uuid.uuid4().hex}"
    email = f"t-{uuid.uuid4().hex[:10]}@example.com"
    client.identities[token] = _identity(token, email)  # type: ignore[attr-defined]
    user = _sign_in(client, token)
    slug = None
    workshop_id = None

    async def setup() -> tuple[str, uuid.UUID]:
        engine = create_async_engine(get_settings().database_url)
        async with session_maker(engine)() as session:
            _, workshop = await _insert_workshop(session, slug=f"to-{uuid.uuid4().hex[:10]}")
            await session.commit()
            result = workshop.slug, workshop.id
        await engine.dispose()
        return result

    slug, workshop_id = asyncio.run(setup())
    try:
        response = client.post(
            "/api/v1/registrations",
            json={
                "slug": slug,
                "plan": "standard",
                "name": "Rohan Kulkarni",
                "email": email,
                "phone": "9876543210",
            },
            headers=_csrf(client),
        )
        assert response.status_code == 503
        assert response.json()["error"]["code"] == "not_ready"

        async def held() -> tuple[int, str | None]:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                count = await session.scalar(
                    select(func.count())
                    .select_from(SeatHold)
                    .where(SeatHold.workshop_id == workshop_id, SeatHold.state == "held")
                )
                status = await session.scalar(
                    select(Registration.status).where(
                        Registration.user_id == uuid.UUID(str(user["id"])),
                        Registration.workshop_id == workshop_id,
                    )
                )
            await engine.dispose()
            return int(count or 0), status

        live, status = asyncio.run(held())
        assert live == 0
        assert status == "expired"
    finally:
        async def wipe() -> None:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                await _cleanup(session, workshop_id)
            await engine.dispose()

        asyncio.run(wipe())


def test_verify_pending_when_payment_not_captured(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_order(*_args: object, **_kwargs: object) -> str:
        return f"order_{uuid.uuid4().hex[:10]}"

    async def fake_fetch(_settings: object, payment_id: str) -> dict[str, Any]:
        return {
            "id": payment_id,
            "order_id": current["order_id"],
            "amount": 24900,
            "currency": "INR",
            "status": "authorized",
            "created_at": int(time.time()),
        }

    current: dict[str, str] = {}
    monkeypatch.setattr("app.routers.checkout.create_order", fake_order)
    monkeypatch.setattr("app.routers.checkout.fetch_payment", fake_fetch)
    token = f"token-{uuid.uuid4().hex}"
    email = f"t-{uuid.uuid4().hex[:10]}@example.com"
    client.identities[token] = _identity(token, email)  # type: ignore[attr-defined]
    _sign_in(client, token)

    async def setup() -> tuple[str, uuid.UUID]:
        engine = create_async_engine(get_settings().database_url)
        async with session_maker(engine)() as session:
            _, workshop = await _insert_workshop(session, slug=f"pd-{uuid.uuid4().hex[:10]}")
            await session.commit()
            result = workshop.slug, workshop.id
        await engine.dispose()
        return result

    slug, workshop_id = asyncio.run(setup())
    try:
        started = client.post(
            "/api/v1/registrations",
            json={
                "slug": slug,
                "plan": "standard",
                "name": "Rohan Kulkarni",
                "email": email,
                "phone": "9876543210",
            },
            headers=_csrf(client),
        )
        assert started.status_code == 200, started.text
        body = started.json()
        current["order_id"] = body["order_id"]
        payment_id = "pay_pending"
        verified = client.post(
            "/api/v1/payments/verify",
            json={
                "registration_id": body["registration_id"],
                "razorpay_order_id": body["order_id"],
                "razorpay_payment_id": payment_id,
                "razorpay_signature": _verify_signature(body["order_id"], payment_id),
            },
            headers=_csrf(client),
        )
        assert verified.status_code == 200
        assert verified.json()["status"] == "pending"
    finally:
        async def wipe() -> None:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                await _cleanup(session, workshop_id)
            await engine.dispose()

        asyncio.run(wipe())


def test_verify_and_webhook_http_agree(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    order_holder: dict[str, str] = {}

    async def fake_order(*_args: object, **_kwargs: object) -> str:
        order_id = f"order_{uuid.uuid4().hex[:10]}"
        order_holder["order_id"] = order_id
        return order_id

    async def fake_fetch(_settings: object, payment_id: str) -> dict[str, Any]:
        return {
            "id": payment_id,
            "order_id": order_holder["order_id"],
            "amount": 24900,
            "currency": "INR",
            "status": "captured",
            "created_at": int(time.time()),
        }

    monkeypatch.setattr("app.routers.checkout.create_order", fake_order)
    monkeypatch.setattr("app.routers.checkout.fetch_payment", fake_fetch)
    token = f"token-{uuid.uuid4().hex}"
    email = f"t-{uuid.uuid4().hex[:10]}@example.com"
    client.identities[token] = _identity(token, email)  # type: ignore[attr-defined]
    _sign_in(client, token)

    async def setup() -> tuple[str, uuid.UUID]:
        engine = create_async_engine(get_settings().database_url)
        async with session_maker(engine)() as session:
            _, workshop = await _insert_workshop(session, slug=f"hw-{uuid.uuid4().hex[:10]}")
            await session.commit()
            result = workshop.slug, workshop.id
        await engine.dispose()
        return result

    slug, workshop_id = asyncio.run(setup())
    try:
        started = client.post(
            "/api/v1/registrations",
            json={
                "slug": slug,
                "plan": "standard",
                "name": "Rohan Kulkarni",
                "email": email,
                "phone": "9876543210",
                "feature": True,
            },
            headers=_csrf(client),
        )
        assert started.status_code == 200, started.text
        body = started.json()
        payment_id = f"pay_{uuid.uuid4().hex[:10]}"
        verify_payload = {
            "registration_id": body["registration_id"],
            "razorpay_order_id": body["order_id"],
            "razorpay_payment_id": payment_id,
            "razorpay_signature": _verify_signature(body["order_id"], payment_id),
        }
        webhook_body = _captured_body(body["order_id"], payment_id)
        event_id = f"evt-{uuid.uuid4().hex}"

        def verify() -> httpx.Response:
            return client.post(
                "/api/v1/payments/verify",
                json=verify_payload,
                headers=_csrf(client),
            )

        def webhook() -> httpx.Response:
            return client.post(
                "/api/v1/webhooks/razorpay",
                content=webhook_body,
                headers=_webhook_headers(webhook_body, event_id),
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            verify_future = pool.submit(verify)
            webhook_future = pool.submit(webhook)
            verify_response = verify_future.result(timeout=10)
            webhook_response = webhook_future.result(timeout=10)
        assert verify_response.status_code == 200, verify_response.text
        assert webhook_response.status_code == 200, webhook_response.text
        assert "registration_id" in verify_response.json()

        async def counts() -> tuple[int, int]:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                payments = await session.scalar(
                    select(func.count()).select_from(Payment).where(Payment.razorpay_payment_id == payment_id)
                )
                passes = await session.scalar(
                    select(func.count())
                    .select_from(Pass)
                    .where(Pass.registration_id == uuid.UUID(body["registration_id"]))
                )
            await engine.dispose()
            return int(payments or 0), int(passes or 0)

        payment_count, pass_count = asyncio.run(counts())
        assert payment_count == 1
        assert pass_count == 1
    finally:
        async def wipe() -> None:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                await session.execute(delete(WebhookEvent).where(WebhookEvent.event_id == event_id))
                await _cleanup(session, workshop_id)
            await engine.dispose()

        asyncio.run(wipe())


def test_reuse_pending_order_updates_plan(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    orders: list[str] = []

    async def fake_order(*_args: object, **_kwargs: object) -> str:
        order_id = f"order_{uuid.uuid4().hex[:10]}"
        orders.append(order_id)
        return order_id

    monkeypatch.setattr("app.routers.checkout.create_order", fake_order)
    token = f"token-{uuid.uuid4().hex}"
    email = f"t-{uuid.uuid4().hex[:10]}@example.com"
    client.identities[token] = _identity(token, email)  # type: ignore[attr-defined]
    _sign_in(client, token)

    async def setup() -> tuple[str, uuid.UUID]:
        engine = create_async_engine(get_settings().database_url)
        async with session_maker(engine)() as session:
            _, workshop = await _insert_workshop(session, slug=f"pl-{uuid.uuid4().hex[:10]}")
            await session.commit()
            result = workshop.slug, workshop.id
        await engine.dispose()
        return result

    slug, workshop_id = asyncio.run(setup())
    payload = {
        "slug": slug,
        "plan": "standard",
        "name": "Rohan Kulkarni",
        "email": email,
        "phone": "9876543210",
        "feature": False,
    }
    try:
        first = client.post("/api/v1/registrations", json=payload, headers=_csrf(client))
        assert first.status_code == 200, first.text
        payload["plan"] = "early"
        payload["feature"] = True
        second = client.post("/api/v1/registrations", json=payload, headers=_csrf(client))
        assert second.status_code == 200, second.text
        assert second.json()["amount"] == 19900
        assert second.json()["order_id"] != first.json()["order_id"]
        assert len(orders) == 2

        async def plan() -> str | None:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                value = await session.scalar(
                    select(Registration.plan).where(Registration.id == uuid.UUID(second.json()["registration_id"]))
                )
            await engine.dispose()
            return value

        assert asyncio.run(plan()) == "early"
    finally:
        async def wipe() -> None:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                await _cleanup(session, workshop_id)
            await engine.dispose()

        asyncio.run(wipe())


def test_registration_rejects_missing_phone(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_order(*_args: object, **_kwargs: object) -> str:
        return f"order_{uuid.uuid4().hex[:10]}"

    monkeypatch.setattr("app.routers.checkout.create_order", fake_order)
    token = f"token-{uuid.uuid4().hex}"
    email = f"t-{uuid.uuid4().hex[:10]}@example.com"
    client.identities[token] = _identity(token, email)  # type: ignore[attr-defined]
    _sign_in(client, token)

    async def setup() -> tuple[str, uuid.UUID]:
        engine = create_async_engine(get_settings().database_url)
        async with session_maker(engine)() as session:
            _, workshop = await _insert_workshop(session, slug=f"ph-{uuid.uuid4().hex[:10]}")
            await session.commit()
            result = workshop.slug, workshop.id
        await engine.dispose()
        return result

    slug, workshop_id = asyncio.run(setup())
    try:
        response = client.post(
            "/api/v1/registrations",
            json={
                "slug": slug,
                "plan": "standard",
                "name": "Rohan Kulkarni",
                "email": "other@example.com",
            },
            headers=_csrf(client),
        )
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "validation_error"
    finally:
        async def wipe() -> None:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                await _cleanup(session, workshop_id)
            await engine.dispose()

        asyncio.run(wipe())


def test_registration_uses_session_email(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_order(*_args: object, **_kwargs: object) -> str:
        return f"order_{uuid.uuid4().hex[:10]}"

    monkeypatch.setattr("app.routers.checkout.create_order", fake_order)
    token = f"token-{uuid.uuid4().hex}"
    email = f"t-{uuid.uuid4().hex[:10]}@example.com"
    client.identities[token] = _identity(token, email)  # type: ignore[attr-defined]
    _sign_in(client, token)

    async def setup() -> tuple[str, uuid.UUID]:
        engine = create_async_engine(get_settings().database_url)
        async with session_maker(engine)() as session:
            _, workshop = await _insert_workshop(session, slug=f"em-{uuid.uuid4().hex[:10]}")
            await session.commit()
            result = workshop.slug, workshop.id
        await engine.dispose()
        return result

    slug, workshop_id = asyncio.run(setup())
    try:
        response = client.post(
            "/api/v1/registrations",
            json={
                "slug": slug,
                "plan": "standard",
                "name": "Rohan Kulkarni",
                "email": "other@example.com",
                "phone": "9876543210",
            },
            headers=_csrf(client),
        )
        assert response.status_code == 200, response.text

        async def stored() -> str | None:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                value = await session.scalar(
                    select(Registration.email).where(
                        Registration.id == uuid.UUID(response.json()["registration_id"])
                    )
                )
            await engine.dispose()
            return value

        assert asyncio.run(stored()) == email
    finally:
        async def wipe() -> None:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                await _cleanup(session, workshop_id)
            await engine.dispose()

        asyncio.run(wipe())


def test_registration_rejects_invalid_phone(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_order(*_args: object, **_kwargs: object) -> str:
        return f"order_{uuid.uuid4().hex[:10]}"

    monkeypatch.setattr("app.routers.checkout.create_order", fake_order)
    token = f"token-{uuid.uuid4().hex}"
    email = f"t-{uuid.uuid4().hex[:10]}@example.com"
    client.identities[token] = _identity(token, email)  # type: ignore[attr-defined]
    _sign_in(client, token)

    async def setup() -> tuple[str, uuid.UUID]:
        engine = create_async_engine(get_settings().database_url)
        async with session_maker(engine)() as session:
            _, workshop = await _insert_workshop(session, slug=f"badp-{uuid.uuid4().hex[:10]}")
            await session.commit()
            result = workshop.slug, workshop.id
        await engine.dispose()
        return result

    slug, workshop_id = asyncio.run(setup())
    try:
        response = client.post(
            "/api/v1/registrations",
            json={
                "slug": slug,
                "plan": "standard",
                "name": "Rohan Kulkarni",
                "email": email,
                "phone": "123",
            },
            headers=_csrf(client),
        )
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "validation_error"
    finally:
        async def wipe() -> None:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                await _cleanup(session, workshop_id)
            await engine.dispose()

        asyncio.run(wipe())


def test_paid_verify_queues_seat_reserved_email(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    jobs: list[dict[str, object]] = []

    async def fake_order(*_args: object, **_kwargs: object) -> str:
        return f"order_{uuid.uuid4().hex[:10]}"

    async def fake_fetch(_settings: object, payment_id: str) -> dict[str, Any]:
        return {
            "id": payment_id,
            "order_id": current["order_id"],
            "amount": 24900,
            "currency": "INR",
            "status": "captured",
            "created_at": int(time.time()),
        }

    async def capture(_redis: object, job: dict[str, object]) -> None:
        jobs.append(job)

    current: dict[str, str] = {}
    monkeypatch.setattr("app.routers.checkout.create_order", fake_order)
    monkeypatch.setattr("app.routers.checkout.fetch_payment", fake_fetch)
    monkeypatch.setattr("app.jobs.seat_reserved.enqueue", capture)
    settings = get_settings()
    previous_key = settings.resend_api_key
    settings.resend_api_key = previous_key or "test-not-sent"
    token = f"token-{uuid.uuid4().hex}"
    email = f"t-{uuid.uuid4().hex[:10]}@example.com"
    client.identities[token] = _identity(token, email)  # type: ignore[attr-defined]
    _sign_in(client, token)

    async def setup() -> tuple[str, uuid.UUID]:
        engine = create_async_engine(get_settings().database_url)
        async with session_maker(engine)() as session:
            _, workshop = await _insert_workshop(session, slug=f"em-{uuid.uuid4().hex[:10]}")
            await session.commit()
            result = workshop.slug, workshop.id
        await engine.dispose()
        return result

    slug, workshop_id = asyncio.run(setup())
    try:
        started = client.post(
            "/api/v1/registrations",
            json={
                "slug": slug,
                "plan": "standard",
                "name": "Rohan Kulkarni",
                "email": email,
                "phone": "9876543210",
            },
            headers=_csrf(client),
        )
        assert started.status_code == 200, started.text
        body = started.json()
        current["order_id"] = body["order_id"]
        payment_id = f"pay_{uuid.uuid4().hex[:10]}"
        verified = client.post(
            "/api/v1/payments/verify",
            json={
                "registration_id": body["registration_id"],
                "razorpay_order_id": body["order_id"],
                "razorpay_payment_id": payment_id,
                "razorpay_signature": _verify_signature(body["order_id"], payment_id),
            },
            headers=_csrf(client),
        )
        assert verified.status_code == 200, verified.text
        assert "status" not in verified.json()
        assert len(jobs) == 1
        assert jobs[0]["kind"] == "email.seat_reserved"
        assert jobs[0]["to"] == email
        assert jobs[0]["idempotency_key"] == f"seat-reserved:{body['registration_id']}"
        assert "meet.google" not in str(jobs[0]).lower()
        again = client.post(
            "/api/v1/payments/verify",
            json={
                "registration_id": body["registration_id"],
                "razorpay_order_id": body["order_id"],
                "razorpay_payment_id": payment_id,
                "razorpay_signature": _verify_signature(body["order_id"], payment_id),
            },
            headers=_csrf(client),
        )
        assert again.status_code == 200
        assert len(jobs) == 1
    finally:
        settings.resend_api_key = previous_key

        async def wipe() -> None:
            engine = create_async_engine(get_settings().database_url)
            async with session_maker(engine)() as session:
                await _cleanup(session, workshop_id)
            await engine.dispose()

        asyncio.run(wipe())
