import json

import pytest
from app.config import get_settings
from app.queue import DEAD_KEY, JOBS_KEY, dispatch
from redis.asyncio import Redis


@pytest.fixture
async def redis() -> Redis:
    get_settings.cache_clear()
    client = Redis.from_url(get_settings().redis_url)
    await client.delete(JOBS_KEY, DEAD_KEY)
    try:
        yield client
    finally:
        await client.delete(JOBS_KEY, DEAD_KEY)
        await client.aclose()
        get_settings.cache_clear()


async def test_unknown_job_is_kept_on_the_dead_letter_list(redis: Redis) -> None:
    raw = json.dumps({"kind": "not-registered"}).encode()
    await dispatch(redis, raw)
    stored = await redis.lrange(DEAD_KEY, 0, -1)
    assert stored == [raw]
