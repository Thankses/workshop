import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import TimeoutError as RedisTimeoutError

JOBS_KEY = "thankses:jobs"
DEAD_KEY = "thankses:jobs:dead"

Handler = Callable[[dict[str, Any]], Awaitable[None]]
HANDLERS: dict[str, Handler] = {}

logger = logging.getLogger("thankses.worker")


async def enqueue(redis: Redis, job: dict[str, Any]) -> None:
    await redis.rpush(JOBS_KEY, json.dumps(job).encode())


async def dispatch(redis: Redis, raw: bytes) -> None:
    try:
        job = json.loads(raw)
    except json.JSONDecodeError:
        await redis.rpush(DEAD_KEY, raw)
        logger.error("job was not json")
        return
    if not isinstance(job, dict):
        await redis.rpush(DEAD_KEY, raw)
        logger.error("job was not an object")
        return
    kind = job.get("kind")
    handler = HANDLERS.get(kind) if isinstance(kind, str) else None
    if handler is None:
        await redis.rpush(DEAD_KEY, raw)
        logger.error("no handler for job", extra={"kind": kind if isinstance(kind, str) else ""})
        return
    try:
        await handler(job)
    except Exception:
        await redis.rpush(DEAD_KEY, raw)
        logger.error("job failed", extra={"kind": kind})


async def run_worker(redis: Redis) -> None:
    while True:
        try:
            item = await redis.blpop([JOBS_KEY], timeout=5)
        except RedisTimeoutError:
            continue
        except RedisConnectionError:
            logger.warning("queue connection lost")
            await asyncio.sleep(1)
            continue
        if item is None:
            continue
        _, raw = item
        if isinstance(raw, str):
            raw = raw.encode()
        await dispatch(redis, raw)
