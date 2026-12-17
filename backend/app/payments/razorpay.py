import logging
from datetime import UTC, datetime
from typing import Any

import httpx

from app.config import Settings

logger = logging.getLogger("thankses.checkout")

RAZORPAY_TIMEOUT = 20


class RazorpayError(Exception):
    pass


class RazorpayTimeout(RazorpayError):
    pass


def _auth(settings: Settings) -> tuple[str, str]:
    return settings.razorpay_key_id, settings.razorpay_key_secret


async def create_order(settings: Settings, receipt: str, amount: int, registration_id: str) -> str:
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        raise RazorpayError("not configured")
    try:
        async with httpx.AsyncClient(timeout=RAZORPAY_TIMEOUT) as client:
            response = await client.post(
                "https://api.razorpay.com/v1/orders",
                auth=_auth(settings),
                json={
                    "amount": amount,
                    "currency": "INR",
                    "receipt": receipt,
                    "notes": {"registration_id": registration_id},
                },
            )
    except httpx.TimeoutException as exc:
        logger.warning("razorpay order timed out")
        raise RazorpayTimeout from exc
    except httpx.HTTPError as exc:
        logger.warning("razorpay order unreachable")
        raise RazorpayError from exc
    if response.status_code in {401, 403}:
        logger.warning("razorpay rejected credentials")
        raise RazorpayError("credentials rejected")
    if response.status_code >= 400:
        logger.warning("razorpay order failed status=%s", response.status_code)
        raise RazorpayError("order failed")
    try:
        payload: Any = response.json()
    except ValueError as exc:
        raise RazorpayError("invalid order response") from exc
    order_id = payload.get("id") if isinstance(payload, dict) else None
    if not isinstance(order_id, str) or not order_id:
        raise RazorpayError("missing order id")
    return order_id


async def fetch_payment(settings: Settings, payment_id: str) -> dict[str, Any] | None:
    if not settings.razorpay_key_id or not settings.razorpay_key_secret:
        return None
    try:
        async with httpx.AsyncClient(timeout=RAZORPAY_TIMEOUT) as client:
            response = await client.get(
                f"https://api.razorpay.com/v1/payments/{payment_id}",
                auth=_auth(settings),
            )
    except httpx.TimeoutException:
        logger.warning("razorpay payment fetch timed out")
        return None
    except httpx.HTTPError:
        logger.warning("razorpay payment fetch unreachable")
        return None
    if response.status_code >= 400:
        logger.warning("razorpay payment fetch status=%s", response.status_code)
        return None
    try:
        payload: Any = response.json()
    except ValueError:
        return None
    return payload if isinstance(payload, dict) else None


def captured_at(payload: dict[str, Any]) -> datetime:
    raw = payload.get("created_at")
    if isinstance(raw, int) and raw > 0:
        return datetime.fromtimestamp(raw, tz=UTC)
    return datetime.now(UTC)
