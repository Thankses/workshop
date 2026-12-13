from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import text

router = APIRouter()


@router.get("/health/live")
async def live() -> dict[str, str]:
    return {"status": "live"}


@router.get("/health/ready")
async def ready(request: Request) -> dict[str, str]:
    engine = request.app.state.engine
    redis = request.app.state.redis
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        pong = await redis.ping()
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Dependencies are not ready") from exc
    if pong is not True:
        raise HTTPException(status_code=503, detail="Dependencies are not ready")
    return {"status": "ready"}
