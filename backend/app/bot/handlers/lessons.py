import uuid

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai import get_tutor
from app.bot.keyboards.keyboards import lesson_actions, lessons_keyboard, level_keyboard
from app.bot.states.states import LessonFlow
from app.bot.utils import esc
from app.models import Lesson
from app.services import content_service, quiz_service

router = Router(name="lessons")


@router.callback_query(F.data.startswith("lessons:list:"))
async def cb_lessons_list(callback: CallbackQuery, session: AsyncSession) -> None:
    slug = callback.data.rsplit(":", 1)[1]
    subject = await content_service.get_subject_by_slug(session, slug)
    if subject is None:
        await callback.answer("Subject not found", show_alert=True)
        return
    levels = await content_service.get_levels_for_subject(session, subject.id)
    if levels:
        await callback.message.edit_text(
            f"Pick a level for *{esc(subject.name_en)}*:",
            reply_markup=level_keyboard(levels, subject.slug),
        )
    else:
        lessons = await content_service.list_lessons(session, subject.id)
        if not lessons:
            await callback.message.edit_text("No lessons yet — check back soon! 📚")
            await callback.answer()
            return
        await callback.message.edit_text(
            f"Lessons for *{esc(subject.name_en)}*:",
            reply_markup=lessons_keyboard(lessons, subject.slug),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("level:"))
async def cb_level(callback: CallbackQuery, session: AsyncSession) -> None:
    _, level_id, subject_slug = callback.data.split(":", 2)
    subject = await content_service.get_subject_by_slug(session, subject_slug)
    if subject is None:
        await callback.answer("Subject not found", show_alert=True)
        return
    lessons = await content_service.list_lessons(session, subject.id, uuid.UUID(level_id))
    if not lessons:
        lessons = await content_service.list_lessons(session, subject.id)
    if not lessons:
        await callback.message.edit_text("No lessons at this level yet — try another level or subject.")
        await callback.answer()
        return
    await callback.message.edit_text(
        "Choose a lesson:", reply_markup=lessons_keyboard(lessons, subject_slug)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("lesson:view:"))
async def cb_lesson_view(callback: CallbackQuery, learner, session: AsyncSession) -> None:
    lesson_id = uuid.UUID(callback.data.rsplit(":", 1)[1])
    lesson = await content_service.get_lesson(session, lesson_id)
    if lesson is None:
        await callback.answer("Lesson not found", show_alert=True)
        return
    content = lesson.content_am if learner.preferred_language == "am" else lesson.content_en
    title = lesson.title_am if learner.preferred_language == "am" else lesson.title_en
    await callback.message.edit_text(
        f"📗 *{esc(title)}*\n\n{esc(content)}",
        reply_markup=lesson_actions(lesson.id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("lesson:done:"))
async def cb_lesson_done(
    callback: CallbackQuery, learner, session: AsyncSession
) -> None:
    lesson_id = uuid.UUID(callback.data.rsplit(":", 1)[1])
    await quiz_service.mark_lesson_complete(session, learner, lesson_id)
    await session.commit()
    await callback.message.edit_text(
        "🎉 Wonderful! Lesson complete! You earned 5 stars ⭐\n\nWhat next?",
        reply_markup=lesson_actions(lesson_id),
    )
    await callback.answer("Great job!")


@router.callback_query(F.data.startswith("tutor:lesson:"))
async def cb_tutor_lesson(
    callback: CallbackQuery, learner, session: AsyncSession, state: FSMContext
) -> None:
    lesson_id = uuid.UUID(callback.data.rsplit(":", 1)[1])
    lesson = await content_service.get_lesson(session, lesson_id)
    if lesson is None:
        await callback.answer("Lesson not found", show_alert=True)
        return
    await state.set_state(LessonFlow.ask_tutor)
    await state.update_data(lesson_id=str(lesson.id))
    tutor = get_tutor()
    reply = await tutor.teach_lesson(session, learner, lesson)
    await callback.message.answer(reply)
    await callback.message.answer(
        "Have a question about this lesson? Just type it! 💬",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("tutor:ask:"))
async def cb_tutor_ask(callback: CallbackQuery, state: FSMContext) -> None:
    slug = callback.data.rsplit(":", 1)[1]
    await state.set_state(LessonFlow.ask_tutor)
    await state.update_data(subject_slug=slug)
    await callback.message.answer(
        "Ask me anything about this subject! 🤖\n(Or send /cancel to stop)"
    )
    await callback.answer()


@router.message(LessonFlow.ask_tutor)
async def tutor_chat(
    message: Message, learner, session: AsyncSession, state: FSMContext
) -> None:
    if message.text and message.text.strip().lower() in {"/cancel", "cancel", "stop"}:
        await state.clear()
        await message.answer("No problem! Pick something else to learn. 📚")
        return

    data = await state.get_data()
    lesson = None
    subject = None
    if lesson_id := data.get("lesson_id"):
        lesson = await content_service.get_lesson(session, uuid.UUID(lesson_id))
        if lesson:
            subject = lesson.subject
    elif slug := data.get("subject_slug"):
        subject = await content_service.get_subject_by_slug(session, slug)

    tutor = get_tutor()
    reply = await tutor.answer_question(
        session, learner, subject, message.text or "", lesson
    )
    await message.answer(reply)
