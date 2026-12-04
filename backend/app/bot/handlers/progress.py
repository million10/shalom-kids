from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.keyboards import (
    age_group_keyboard,
    back_to_menu,
    language_keyboard,
    main_menu,
    settings_menu,
)
from app.bot.utils import esc
from app.models import AGE_GROUP_LABELS, AgeGroup, UserSettings
from app.services import quiz_service, user_service

router = Router(name="progress")


@router.message(Command("progress"))
async def cmd_progress(message: Message, learner, session: AsyncSession) -> None:
    stats = await quiz_service.learner_stats(session, learner)
    await message.answer(_format_stats(stats), reply_markup=main_menu())


@router.callback_query(F.data == "progress:view")
async def cb_progress(callback: CallbackQuery, learner, session: AsyncSession) -> None:
    stats = await quiz_service.learner_stats(session, learner)
    await callback.message.edit_text(_format_stats(stats), reply_markup=back_to_menu())
    await callback.answer()


def _format_stats(stats: dict) -> str:
    lines = [
        "⭐ *My Progress*",
        f"Stars: {stats['stars']} ⭐",
        f"Level: {stats['level']}",
        f"Quizzes taken: {stats['quizzes_taken']}",
        f"Lessons completed: {stats['lessons_completed']}",
        f"Average quiz score: {stats['average_score']}%",
        "",
        "🎯 Today's goal:",
        f"{'✅' if stats['goal_met'] else '⬜'} {stats['stars_today']}/{stats['daily_goal']} stars today",
        f"Quizzes today: {stats['quizzes_today']}",
    ]
    if stats["achievements"]:
        lines.append("\n🏆 Achievements:")
        for ach in stats["achievements"]:
            lines.append(f"{ach.icon} {esc(ach.name_en)}")
    return "\n".join(lines)


# ---------- Settings ----------

@router.message(Command("settings"))
async def cmd_settings(message: Message) -> None:
    await message.answer("⚙️ *Settings*\nWhat would you like to change?", reply_markup=settings_menu())


@router.callback_query(F.data == "settings:menu")
async def cb_settings_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text("⚙️ *Settings*\nWhat would you like to change?", reply_markup=settings_menu())
    await callback.answer()


@router.callback_query(F.data == "settings:lang")
async def cb_settings_lang(callback: CallbackQuery) -> None:
    await callback.message.edit_text("Choose your language:", reply_markup=language_keyboard())
    await callback.answer()


@router.callback_query(F.data.startswith("lang:"))
async def cb_set_lang(callback: CallbackQuery, learner, db_user, session: AsyncSession) -> None:
    lang = callback.data.split(":", 1)[1]
    learner.preferred_language = lang
    result = await session.execute(
        select(UserSettings).where(UserSettings.user_id == db_user.id)
    )
    settings = result.scalar_one_or_none()
    if settings:
        settings.language = lang
    await session.commit()
    await callback.message.edit_text(
        "✅ Language updated!" + (" አማርኛ" if lang == "am" else " English"),
        reply_markup=settings_menu(),
    )
    await callback.answer()


@router.callback_query(F.data == "settings:age")
async def cb_settings_age(callback: CallbackQuery) -> None:
    await callback.message.edit_text("🎂 Pick your age group:", reply_markup=age_group_keyboard())
    await callback.answer()


@router.callback_query(F.data == "settings:reminders")
async def cb_settings_reminders(callback: CallbackQuery, db_user, session: AsyncSession) -> None:
    result = await session.execute(
        select(UserSettings).where(UserSettings.user_id == db_user.id)
    )
    settings = result.scalar_one_or_none()
    if settings:
        settings.daily_reminders = not settings.daily_reminders
        await session.commit()
        state = "ON 🔔" if settings.daily_reminders else "OFF"
        await callback.message.edit_text(f"Daily reminders: {state}", reply_markup=settings_menu())
    await callback.answer()


@router.callback_query(F.data == "settings:ai")
async def cb_settings_ai(callback: CallbackQuery, db_user, session: AsyncSession) -> None:
    result = await session.execute(
        select(UserSettings).where(UserSettings.user_id == db_user.id)
    )
    settings = result.scalar_one_or_none()
    if settings:
        settings.ai_tutor_enabled = not settings.ai_tutor_enabled
        await session.commit()
        state = "ON 🤖" if settings.ai_tutor_enabled else "OFF"
        await callback.message.edit_text(f"AI tutor: {state}", reply_markup=settings_menu())
    await callback.answer()
