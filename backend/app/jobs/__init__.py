from collections.abc import Awaitable, Callable
from typing import Any

from app.jobs.email_sign_in import handle as send_sign_in_email

Handler = Callable[[dict[str, Any]], Awaitable[None]]


def register_jobs(handlers: dict[str, Handler]) -> None:
    handlers["email.sign_in"] = send_sign_in_email
