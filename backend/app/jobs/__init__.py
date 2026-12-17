from collections.abc import Awaitable, Callable
from typing import Any

from app.jobs.email_sign_in import handle as send_sign_in_email
from app.jobs.seat_reserved import handle as send_seat_reserved_email

Handler = Callable[[dict[str, Any]], Awaitable[None]]


def register_jobs(handlers: dict[str, Handler]) -> None:
    handlers["email.sign_in"] = send_sign_in_email
    handlers["email.seat_reserved"] = send_seat_reserved_email
