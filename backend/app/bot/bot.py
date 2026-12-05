from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from app.bot.handlers import games, lessons, misc, parent, progress, quiz, start, stories
from app.core.config import get_settings


def create_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())

    dp.include_router(start.router)
    dp.include_router(stories.router)
    dp.include_router(lessons.router)
    dp.include_router(quiz.router)
    dp.include_router(progress.router)
    dp.include_router(parent.router)
    dp.include_router(games.router)
    dp.include_router(misc.router)
    return dp


def create_bot() -> Bot:
    settings = get_settings()
    return Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN),
    )
