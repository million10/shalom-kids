from datetime import datetime, timezone
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import async_session_factory
from app.models import LearningSession
from app.services import user_service


async def _track_session(session: AsyncSession, learner) -> None:
    """Create today's learning session or bump its message count."""
    today = datetime.now(timezone.utc).date()
    result = await session.execute(
        select(LearningSession)
        .where(LearningSession.learner_profile_id == learner.id)
        .order_by(LearningSession.started_at.desc())
        .limit(1)
    )
    current = result.scalar_one_or_none()
    if current is None or current.started_at.date() != today:
        session.add(
            LearningSession(
                learner_profile_id=learner.id,
                started_at=datetime.now(timezone.utc),
            )
        )
    else:
        current.messages_count += 1
    await session.flush()


class UserContextMiddleware(BaseMiddleware):
    """Ensures every Telegram user has a User + LearnerProfile, injected into handler data."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        async with async_session_factory() as session:
            db_user = await user_service.get_or_create_user(
                session, user.id, user.username, user.first_name
            )
            profile = await user_service.get_or_create_learner_profile(
                session, db_user, display_name=user.first_name or "Learner"
            )
            await _track_session(session, profile)
            await session.commit()
            data["db_user"] = db_user
            data["learner"] = profile
            data["session"] = session
            try:
                return await handler(event, data)
            finally:
                await session.close()


class DbSessionMiddleware(BaseMiddleware):
    """Provides a session for handlers that don't go through UserContextMiddleware."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if "session" in data:
            return await handler(event, data)
        async with async_session_factory() as session:
            data["session"] = session
            try:
                return await handler(event, data)
            finally:
                await session.close()
