import random
import uuid

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.bot.keyboards.keyboards import (
    back_to_menu,
    difficulty_keyboard,
    fill_blank_hint_keyboard,
    main_menu,
    question_keyboard,
    subject_keyboard,
)
from app.bot.utils import esc
from app.bot.states.states import QuizFlow
from app.models import (
    Achievement,
    Difficulty,
    LearnerProfile,
    Question,
    QuizAttempt,
    Subject,
)
from app.services import content_service, quiz_service

router = Router(name="quiz")

TYPE_EMOJI = {"mcq": "🔘", "true_false": "✅", "fill_blank": "✍️"}

CORRECT_PHRASES = [
    "✅ Correct! Awesome!",
    "🎉 Yes! You got it!",
    "⭐ Brilliant answer!",
    "🌟 Super smart! That's right!",
    "👏 Correct! You're on fire!",
    "💪 Yes! Keep it up!",
]

OOPS_PHRASES = [
    "😅 Not quite — but every mistake helps you learn!",
    "🤔 Almost! Don't worry, you'll nail the next one!",
    "💪 Good try! Mistakes are how brains grow!",
    "🌱 That's okay! Practice makes perfect!",
    "😊 Not this time, but you're getting stronger!",
]


def _progress_bar(done: int, total: int, width: int = 8) -> str:
    filled = round(done / total * width) if total else 0
    return "▰" * filled + "▱" * (width - filled)


def _stars_line(score: int) -> str:
    return "⭐" * min(score, 10) + (f" +{score - 10}" if score > 10 else "") or "—"


async def _active_attempt(session: AsyncSession, learner: LearnerProfile) -> QuizAttempt | None:
    result = await session.execute(
        select(QuizAttempt)
        .where(
            QuizAttempt.learner_profile_id == learner.id,
            QuizAttempt.finished_at.is_(None),
        )
        .order_by(QuizAttempt.started_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


@router.message(Command("quiz"))
async def cmd_quiz(message: Message, session: AsyncSession) -> None:
    subjects = await content_service.list_subjects(session)
    await message.answer("Pick a subject for your quiz! 🧠", reply_markup=subject_keyboard(subjects))


@router.callback_query(F.data == "quiz:pick")
async def cb_quiz_pick(callback: CallbackQuery, session: AsyncSession) -> None:
    subjects = await content_service.list_subjects(session)
    await callback.message.edit_text(
        "Pick a subject for your quiz! 🧠", reply_markup=subject_keyboard(subjects)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("quiz:start:"))
async def cb_quiz_start_subject(callback: CallbackQuery, session: AsyncSession) -> None:
    slug = callback.data.rsplit(":", 1)[1]
    subject = await content_service.get_subject_by_slug(session, slug)
    if subject is None:
        await callback.answer("Subject not found", show_alert=True)
        return
    await callback.message.edit_text(
        f"⚡ *{esc(subject.name_en)} Quiz Challenge!* ⚡\n\n"
        "5 questions · earn stars ⭐ · badges 🏅\n"
        "Choose your difficulty:",
        reply_markup=difficulty_keyboard(subject.slug),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("quiz:diff:"))
async def cb_quiz_difficulty(
    callback: CallbackQuery, learner, session: AsyncSession, state: FSMContext
) -> None:
    parts = callback.data.split(":")
    slug, diff = parts[2], parts[3]
    subject = await content_service.get_subject_by_slug(session, slug)
    if subject is None:
        await callback.answer("Subject not found", show_alert=True)
        return

    difficulty = None if diff == "any" else Difficulty(diff)
    attempt, questions = await quiz_service.start_quiz(
        session, learner, subject.id, difficulty
    )
    if not questions:
        await callback.message.edit_text("No questions available for this subject yet!")
        await session.commit()
        await callback.answer()
        return

    await state.set_state(QuizFlow.answering)
    await state.update_data(
        attempt_id=str(attempt.id),
        subject_id=str(subject.id),
        subject_name=subject.name_en,
        questions=[str(q.id) for q in questions],
        index=0,
    )
    await session.commit()
    await _send_question(callback.message, state, session, learner)
    await callback.answer()


async def _send_question(message, state: FSMContext, session: AsyncSession, learner) -> None:
    data = await state.get_data()
    questions = data["questions"]
    index = data["index"]
    if index >= len(questions):
        await _finish_quiz(message, state, session, learner)
        return

    question = await content_service.get_question(session, uuid.UUID(questions[index]))
    if question is None:
        data["index"] = index + 1
        await state.set_data(data)
        await _send_question(message, state, session, learner)
        return

    q_text = esc(question.question_am if learner.preferred_language == "am" else question.question_en)
    if question.question_am and learner.preferred_language == "am":
        q_text = f"{esc(question.question_en)}\n{esc(question.question_am)}"

    total = len(questions)
    score_so_far = data.get("score", 0)
    bar = _progress_bar(index, total)
    emoji = TYPE_EMOJI.get(question.type.value, "❓")
    header = (
        f"{emoji} *{esc(data.get('subject_name', ''))} Quiz*\n"
        f"{bar}  Question {index + 1}/{total}\n"
        f"Stars so far: {_stars_line(score_so_far)}\n\n"
        f"{q_text}"
    )

    if question.type.value == "fill_blank":
        await message.answer(header + "\n\n_(Type your answer)_", reply_markup=fill_blank_hint_keyboard())
    else:
        await message.answer(header, reply_markup=question_keyboard(question))


@router.callback_query(F.data.startswith("quiz:ans:"), QuizFlow.answering)
async def cb_quiz_answer(
    callback: CallbackQuery, learner, session: AsyncSession, state: FSMContext
) -> None:
    option_id = uuid.UUID(callback.data.rsplit(":", 1)[1])
    data = await state.get_data()
    question = await content_service.get_question(session, uuid.UUID(data["questions"][data["index"]]))
    if question is None:
        await callback.answer("Question expired", show_alert=True)
        return

    correct = await quiz_service.answer_question(
        session, uuid.UUID(data["attempt_id"]), question, selected_option_id=option_id
    )
    await session.commit()

    explanation = esc(question.explanation_en)
    if learner.preferred_language == "am" and question.explanation_am:
        explanation = f"{esc(question.explanation_en)}\n{esc(question.explanation_am)}"

    if correct:
        data["score"] = data.get("score", 0) + 1
    feedback = random.choice(CORRECT_PHRASES) if correct else random.choice(OOPS_PHRASES)
    if explanation:
        feedback += f"\n\n💡 {explanation}"
    await callback.message.answer(feedback)

    data["index"] += 1
    await state.set_data(data)
    await _send_question(callback.message, state, session, learner)
    await callback.answer()


@router.callback_query(F.data == "quiz:fill", QuizFlow.answering)
async def cb_quiz_fill_prompt(callback: CallbackQuery) -> None:
    await callback.message.answer("Type your answer as a message: ✍️")
    await callback.answer()


@router.message(QuizFlow.answering)
async def quiz_fill_answer(
    message: Message, learner, session: AsyncSession, state: FSMContext
) -> None:
    data = await state.get_data()
    question = await content_service.get_question(session, uuid.UUID(data["questions"][data["index"]]))
    if question is None:
        await message.answer("This question expired. Let's continue!")
        await _send_question(message, state, session, learner)
        return

    correct = await quiz_service.answer_question(
        session, uuid.UUID(data["attempt_id"]), question, answer_text=message.text or ""
    )
    await session.commit()

    if correct:
        data["score"] = data.get("score", 0) + 1
    feedback = random.choice(CORRECT_PHRASES) if correct else "😅 Almost! Check the spelling — you'll get it!"
    await message.answer(feedback)

    data["index"] += 1
    await state.set_data(data)
    await _send_question(message, state, session, learner)


async def _finish_quiz(message, state: FSMContext, session: AsyncSession, learner) -> None:
    data = await state.get_data()
    attempt = await session.get(QuizAttempt, uuid.UUID(data["attempt_id"]))
    result = await quiz_service.finish_quiz(session, attempt, learner)
    await session.commit()
    await state.clear()

    pct = result["score"] / result["total"] * 100 if result["total"] else 0
    if pct >= 90:
        header, cheer = "� QUIZ CHAMPION! 🏆", "INCREDIBLE! You're unstoppable! 🌟🌟🌟"
    elif pct >= 70:
        header, cheer = "🎉 Great quiz! 🎉", "Awesome work — you're a star learner! ⭐"
    elif pct >= 50:
        header, cheer = "👍 Good effort! 👍", "Keep practicing — you're improving every time! 💪"
    else:
        header, cheer = "🌱 Keep going! 🌱", "Every mistake makes your brain stronger! You've got this!"

    lines = [
        header,
        "",
        f"Score: {result['score']}/{result['total']}  ({round(pct)}%)",
        f"⭐ Earned {result['stars_earned']} stars! Total: {result['total_stars']} ⭐",
        "",
        cheer,
    ]
    if result["achievements"]:
        lines.append("\n� New badges:")
        for ach in result["achievements"]:
            lines.append(f"{ach.icon} {esc(ach.name_en)} — {esc(ach.description_en)}")

    await message.answer("\n".join(lines), reply_markup=main_menu())
