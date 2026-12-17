from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import create_async_engine

from app.auth.csrf import install_csrf
from app.config import get_settings
from app.db import session_maker
from app.errors import install_error_handlers, request_id_middleware
from app.health import router as health_router
from app.routers.admin import router as admin_router
from app.routers.auth import router as auth_router
from app.routers.checkout import router as checkout_router
from app.routers.hosting import router as hosting_router
from app.routers.me import router as me_router
from app.routers.public import router as public_router
from app.routers.webhooks import router as webhooks_router
from app.seed import seed_claude


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    engine = create_async_engine(settings.database_url, pool_pre_ping=True)
    redis = Redis.from_url(settings.redis_url, socket_timeout=5, socket_connect_timeout=5)
    app.state.engine = engine
    app.state.sessionmaker = session_maker(engine)
    app.state.redis = redis
    if settings.environment == "development":
        async with app.state.sessionmaker() as session:
            await seed_claude(session)
            await session.commit()
    try:
        yield
    finally:
        await redis.aclose()
        await engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Thankses",
        version="0.1.0",
        lifespan=lifespan,
        openapi_url="/api/v1/openapi.json",
        docs_url="/api/v1/docs",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE"],
        allow_headers=["*"],
    )
    install_csrf(app)
    request_id_middleware(app)
    install_error_handlers(app)
    app.include_router(health_router, prefix="/api/v1")
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(me_router, prefix="/api/v1")
    app.include_router(hosting_router, prefix="/api/v1")
    app.include_router(checkout_router, prefix="/api/v1")
    app.include_router(webhooks_router, prefix="/api/v1")
    app.include_router(admin_router, prefix="/api/v1")
    app.include_router(public_router, prefix="/api/v1")
    return app


app = create_app()
