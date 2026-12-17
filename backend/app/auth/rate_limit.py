import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.http import fail

logger = logging.getLogger("thankses.auth")

EMAIL_LINK_WINDOW = 60 * 60
EMAIL_LINK_PER_ADDRESS = 5
EMAIL_LINK_PER_IP = 20
REGISTRATION_WINDOW = 60 * 60
REGISTRATION_PER_USER = 8
REGISTRATION_PER_IP = 20


async def _allow(redis: Redis, key: str, limit: int, window: int = EMAIL_LINK_WINDOW) -> bool:
    try:
        count = int(await redis.incr(key))
        if count == 1:
            await redis.expire(key, window)
    except RedisError:
        logger.warning("rate limit store is unavailable")
        fail(503, "rate_limit_unavailable", "Try again in a moment")
    return count <= limit


async def allow_admin_login(redis: Redis, ip: str) -> None:
    allowed = await _allow(redis, f"thankses:ratelimit:admin-login:ip:{ip}", 10)
    if not allowed:
        fail(429, "rate_limited", "Too many admin sign-in attempts. Try again later")


async def allow_sign_in_email(redis: Redis, email: str, ip: str) -> None:
    address_ok = await _allow(
        redis,
        f"thankses:ratelimit:email-link:addr:{email}",
        EMAIL_LINK_PER_ADDRESS,
    )
    ip_ok = await _allow(redis, f"thankses:ratelimit:email-link:ip:{ip}", EMAIL_LINK_PER_IP)
    if not address_ok or not ip_ok:
        fail(429, "rate_limited", "Too many sign-in emails. Try again later")


async def allow_registration(redis: Redis, user_id: str, ip: str) -> None:
    user_ok = await _allow(
        redis,
        f"thankses:ratelimit:register:user:{user_id}",
        REGISTRATION_PER_USER,
        REGISTRATION_WINDOW,
    )
    ip_ok = await _allow(
        redis,
        f"thankses:ratelimit:register:ip:{ip}",
        REGISTRATION_PER_IP,
        REGISTRATION_WINDOW,
    )
    if not user_ok or not ip_ok:
        fail(429, "rate_limited", "Too many checkout attempts. Try again later")


THANKS_WINDOW = 60 * 60
THANKS_PER_IP = 10


async def allow_thanks(redis: Redis, ip: str) -> None:
    allowed = await _allow(redis, f"thankses:ratelimit:thanks:ip:{ip}", THANKS_PER_IP, THANKS_WINDOW)
    if not allowed:
        fail(429, "rate_limited", "Too many thanks. Try again later")
