import logging
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.catalog.format import early_is_open
from app.models import HostLedger, Order, Pass, Payment, Registration, SeatHold, Workshop

logger = logging.getLogger("thankses.checkout")


@dataclass(frozen=True)
class ConfirmResult:
    outcome: str
    registration_id: uuid.UUID | None = None


async def confirm_captured_payment(
    session: AsyncSession,
    *,
    razorpay_order_id: str,
    razorpay_payment_id: str,
    amount_paise: int,
    currency: str,
    captured_at: datetime,
) -> ConfirmResult:
    seed_order = await session.scalar(select(Order).where(Order.razorpay_order_id == razorpay_order_id))
    if seed_order is None or seed_order.registration_id is None:
        logger.warning("unknown razorpay order")
        return ConfirmResult("unknown_order")
    seed = await session.get(Registration, seed_order.registration_id)
    if seed is None:
        logger.warning("unknown registration for order")
        return ConfirmResult("unknown_order")

    workshop = await session.scalar(
        select(Workshop).where(Workshop.id == seed.workshop_id).with_for_update()
    )
    if workshop is None:
        logger.warning("unknown workshop for order")
        return ConfirmResult("unknown_order")
    registration = await session.scalar(
        select(Registration).where(Registration.id == seed.id).with_for_update()
    )
    order = await session.scalar(select(Order).where(Order.id == seed_order.id).with_for_update())
    if registration is None or order is None:
        return ConfirmResult("unknown_order")

    existing = await session.scalar(
        select(Payment).where(Payment.razorpay_payment_id == razorpay_payment_id)
    )
    if existing is not None:
        return ConfirmResult("duplicate", registration.id)

    if currency != "INR" or int(amount_paise) != order.amount_paise:
        logger.warning("captured payment amount or currency mismatch")
        return await _flag_refund(session, order, registration, razorpay_payment_id, amount_paise)

    if registration.status == "paid":
        logger.warning("extra captured payment on paid order")
        session.add(
            Payment(
                order_id=order.id,
                razorpay_payment_id=razorpay_payment_id,
                status="refund_due",
                amount_paise=amount_paise,
            )
        )
        return ConfirmResult("extra_payment", registration.id)

    if registration.status == "refund_due":
        session.add(
            Payment(
                order_id=order.id,
                razorpay_payment_id=razorpay_payment_id,
                status="refund_due",
                amount_paise=amount_paise,
            )
        )
        return ConfirmResult("refund_due", registration.id)

    hold = await session.scalar(select(SeatHold).where(SeatHold.registration_id == registration.id))
    hold_live = hold is not None and hold.state == "held" and hold.expires_at > captured_at
    if not hold_live and not await _late_payment_allowed(session, workshop, registration, captured_at):
        return await _flag_refund(
            session,
            order,
            registration,
            razorpay_payment_id,
            amount_paise,
            hold=hold,
        )

    taken = await session.scalar(
        select(func.max(Registration.seat_number)).where(Registration.workshop_id == workshop.id)
    )
    payment = Payment(
        order_id=order.id,
        razorpay_payment_id=razorpay_payment_id,
        status="captured",
        amount_paise=amount_paise,
    )
    session.add(payment)
    await session.flush()
    registration.status = "paid"
    registration.seat_number = int(taken or 0) + 1
    order.status = "paid"
    if hold is not None:
        hold.state = "consumed"
    session.add(Pass(registration_id=registration.id, public_token=secrets.token_urlsafe(32)))
    session.add(
        HostLedger(
            host_id=workshop.host_id,
            payment_id=payment.id,
            gross_paise=amount_paise,
            host_share_paise=None,
            kind="registration",
        )
    )
    return ConfirmResult("paid", registration.id)


async def _flag_refund(
    session: AsyncSession,
    order: Order,
    registration: Registration,
    razorpay_payment_id: str,
    amount_paise: int,
    hold: SeatHold | None = None,
) -> ConfirmResult:
    session.add(
        Payment(
            order_id=order.id,
            razorpay_payment_id=razorpay_payment_id,
            status="refund_due",
            amount_paise=amount_paise,
        )
    )
    if registration.status != "paid":
        registration.status = "refund_due"
        order.status = "refund_due"
    if hold is not None and hold.state == "held":
        hold.state = "expired"
    return ConfirmResult("refund_due", registration.id)


async def _late_payment_allowed(
    session: AsyncSession,
    workshop: Workshop,
    registration: Registration,
    captured_at: datetime,
) -> bool:
    other_paid = await session.scalar(
        select(Registration.id).where(
            Registration.workshop_id == workshop.id,
            Registration.user_id == registration.user_id,
            Registration.status == "paid",
            Registration.id != registration.id,
        )
    )
    if other_paid is not None:
        return False
    other_open = await session.scalar(
        select(Registration.id).where(
            Registration.workshop_id == workshop.id,
            Registration.user_id == registration.user_id,
            Registration.status == "pending",
            Registration.id != registration.id,
        )
    )
    if other_open is not None:
        return False
    if registration.plan == "early" and not early_is_open(workshop.early_bird_ends_at, captured_at):
        return False
    paid = await session.scalar(
        select(func.count())
        .select_from(Registration)
        .where(Registration.workshop_id == workshop.id, Registration.status == "paid")
    )
    holds = await session.scalar(
        select(func.count())
        .select_from(SeatHold)
        .where(
            SeatHold.workshop_id == workshop.id,
            SeatHold.registration_id != registration.id,
            SeatHold.state == "held",
            SeatHold.expires_at > captured_at,
        )
    )
    return int(paid or 0) + int(holds or 0) < workshop.seats
