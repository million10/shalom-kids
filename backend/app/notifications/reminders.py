"""Daily learning reminders via APScheduler.

Sends each learner (who enabled reminders) one rotating item per day:
a daily fact, story suggestion, or quiz challenge — respecting quiet hours
and avoiding duplicate sends via the notifications table.
"""

import logging
import uuid
from datetime import datetime, timezone

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select

from app.core.config import get_settings
from app.core.text import esc
from app.database.session import async_session_factory
from app.models import (
    LearnerProfile,
    Notification,
    Question,
    Story,
    Subject,
    User,
    UserSettings,
)
from app.services import content_service

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()


def _in_quiet_hours(settings: UserSettings, settings_global) -> bool:
    now_hour = datetime.now().hour
    start, end = settings.quiet_hours_start, settings.quiet_hours_end
    if start <= end:
        return start <= now_hour < end
    return now_hour >= start or now_hour < end


async def _already_sent_today(session, user_id: uuid.UUID, kind: str) -> bool:
    today = datetime.now(timezone.utc).date()
    result = await session.execute(
        select(Notification).where(
            Notification.user_id == user_id,
            Notification.type == kind,
        )
    )
    for n in result.scalars():
        if n.sent_at.date() == today:
            return True
    return False


async def send_daily_reminders(bot) -> None:
    settings_global = get_settings()
    if not settings_global.daily_reminder_enabled:
        return

    async with async_session_factory() as session:
        result = await session.execute(
            select(UserSettings, User, LearnerProfile)
            .join(User, UserSettings.user_id == User.id)
            .join(LearnerProfile, LearnerProfile.user_id == User.id)
            .where(UserSettings.daily_reminders.is_(True), User.is_active.is_(True))
        )
        rows = result.all()

        # Pick rotating daily content once per run
        fact = await _daily_fact(session)
        story = await _daily_story(session)

        for user_settings, user, learner in rows:
            try:
                if _in_quiet_hours(user_settings, settings_global):
                    continue
                if await _already_sent_today(session, user.id, "daily_reminder"):
                    continue

                kind = datetime.now().weekday() % 3
                if kind == 0 and fact:
                    text = f"🌟 Good morning, {esc(learner.display_name)}!\n\nDid you know? {esc(fact)}\n\nReady for today's quiz? Tap 🧠 Quiz Challenge!"
                elif kind == 1 and story:
                    text = f"🌟 Good morning, {esc(learner.display_name)}!\n\n📖 Today's story suggestion: *{esc(story.title_en)}*\n\nHappy reading!"
                else:
                    text = f"🌟 Good morning, {esc(learner.display_name)}!\n\n🧠 Daily challenge: take a quiz and earn stars! ⭐"

                await bot.send_message(user.telegram_id, text)
                session.add(
                    Notification(user_id=user.id, type="daily_reminder", payload={"kind": kind})
                )
                await session.commit()
            except Exception:
                logger.exception("Failed to send reminder to user %s", user.id)
                await session.rollback()


async def _daily_fact(session) -> str | None:
    result = await session.execute(
        select(Question)
        .join(Subject, Question.subject_id == Subject.id)
        .where(Subject.slug == "general-knowledge", Question.is_active.is_(True))
        .order_by(Question.created_at)
        .limit(50)
    )
    questions = result.scalars().all()
    if not questions:
        return None
    q = questions[datetime.now().timetuple().tm_yday % len(questions)]
    return q.question_en


async def _daily_story(session) -> Story | None:
    stories = await content_service.list_stories(session, limit=50)
    if not stories:
        return None
    return stories[datetime.now().timetuple().tm_yday % len(stories)]


def start_scheduler(bot) -> None:
    if not get_settings().daily_reminder_enabled:
        logger.info("Daily reminders disabled")
        return
    scheduler.add_job(
        send_daily_reminders,
        trigger=IntervalTrigger(hours=1),
        args=[bot],
        id="daily_reminders",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("Notification scheduler started")


def stop_scheduler() -> None:
    if scheduler.running:
        scheduler.shutdown(wait=False)
