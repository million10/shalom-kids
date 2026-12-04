"""Leora Kids backend entrypoint.

Runs the Telegram bot (polling by default) and the FastAPI API in a single
process — convenient for local dev and single-service deployments (Render,
Fly.io, etc.). Set WEBHOOK_URL for webhook mode (requires a public URL).
"""

import asyncio
import logging
import os

import uvicorn

from app.bot.bot import create_bot, create_dispatcher
from app.bot.middlewares.user_middleware import DbSessionMiddleware, UserContextMiddleware
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.database.session import engine
from app.models.base import Base

logger = logging.getLogger(__name__)


async def run_api() -> None:
    settings = get_settings()
    from app.api.main import app as api_app

    port = int(os.environ.get("PORT", settings.api_port))
    config = uvicorn.Config(
        api_app,
        host=settings.api_host,
        port=port,
        log_level=settings.log_level.lower(),
    )
    server = uvicorn.Server(config)
    logger.info("API listening on %s:%s", settings.api_host, settings.api_port)
    await server.serve()


async def run_bot() -> None:
    settings = get_settings()
    if not settings.bot_token:
        logger.warning("BOT_TOKEN not set — bot will not start. Set it in .env")
        return

    bot = create_bot()
    dp = create_dispatcher()
    dp.message.middleware(UserContextMiddleware())
    dp.callback_query.middleware(UserContextMiddleware())
    dp.message.middleware(DbSessionMiddleware())
    dp.callback_query.middleware(DbSessionMiddleware())

    if settings.webhook_url:
        await bot.set_webhook(
            url=settings.webhook_url,
            secret_token=settings.webhook_secret or None,
        )
        logger.info("Webhook mode: %s", settings.webhook_url)
        # Webhook updates are handled by the FastAPI app; keep process alive.
        while True:
            await asyncio.sleep(3600)
    else:
        from app.notifications.reminders import start_scheduler, stop_scheduler

        logger.info("Starting bot in polling mode...")
        await bot.delete_webhook(drop_pending_updates=True)
        start_scheduler(bot)
        try:
            await dp.start_polling(bot)
        finally:
            stop_scheduler()


async def init_db() -> None:
    """Create tables for local dev. Production uses Alembic migrations."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def main() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)
    logger.info("Leora Kids starting (env=%s)", settings.app_env)
    await init_db()
    if settings.auto_seed:
        from app.seed import main as seed_main

        logger.info("AUTO_SEED enabled — seeding database")
        await seed_main()

    api_task = asyncio.create_task(run_api())
    try:
        await run_bot()
    finally:
        api_task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
