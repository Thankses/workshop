import asyncio
import logging

from redis.asyncio import Redis

from app.config import get_settings
from app.jobs import register_jobs
from app.logging import configure_logging
from app.queue import HANDLERS, run_worker

logger = logging.getLogger("thankses.worker")


async def main() -> None:
    configure_logging()
    settings = get_settings()
    # The client default socket timeout is 5s, the same as an empty BLPOP.
    # A longer socket timeout lets Redis answer "nothing waiting" instead of
    # the client aborting the read and crashing the process.
    redis = Redis.from_url(
        settings.redis_url,
        socket_timeout=30,
        socket_connect_timeout=5,
    )
    try:
        await redis.ping()
        register_jobs(HANDLERS)
        logger.info("worker ready")
        await run_worker(redis)
    finally:
        await redis.aclose()


if __name__ == "__main__":
    asyncio.run(main())
