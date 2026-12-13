import argparse
import asyncio
import sys

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.auth.accounts import grant_admin
from app.auth.values import normalize_email
from app.config import get_settings
from app.seed import seed_claude


async def _seed() -> bool:
    settings = get_settings()
    engine = create_async_engine(settings.database_url)
    try:
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            created = await seed_claude(session)
            await session.commit()
            return created
    finally:
        await engine.dispose()


async def _grant(email: str) -> str:
    settings = get_settings()
    engine = create_async_engine(settings.database_url)
    try:
        factory = async_sessionmaker(engine, expire_on_commit=False)
        async with factory() as session:
            result = await grant_admin(session, email)
            await session.commit()
            return result
    finally:
        await engine.dispose()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    admin = sub.add_parser("create-admin")
    admin.add_argument("--email", required=True)
    sub.add_parser("seed")
    args = parser.parse_args(argv)
    if args.command == "seed":
        created = asyncio.run(_seed())
        print("Seeded the sample workshop." if created else "Sample workshop already exists.")
        return
    if args.command != "create-admin":
        return
    try:
        normalize_email(args.email)
    except ValueError:
        print("Enter a valid email.", file=sys.stderr)
        raise SystemExit(2) from None
    result = asyncio.run(_grant(args.email))
    if result == "granted":
        print("Admin granted.")
    else:
        print("Admin will be granted when this email signs in.")


if __name__ == "__main__":
    main()
