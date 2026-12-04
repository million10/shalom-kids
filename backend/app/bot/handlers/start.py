from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.keyboards import age_group_keyboard, main_menu, subject_keyboard
from app.bot.states.states import Onboarding
from app.bot.utils import esc
from app.models import AGE_GROUP_LABELS, AgeGroup
from app.services import content_service, user_service

router = Router(name="start")

WELCOME = (
    "Hello! Welcome to Leora Kids! 🌟\n\n"
    "I'm Leora, your friendly learning companion.\n\n"
    "What would you like to learn today?"
)

HELP = (
    "I'm Leora! Here's how I can help you learn:\n\n"
    "📚 Learn English, Math, Science, Amharic & more\n"
    "🧠 Take fun quizzes and earn stars ⭐\n"
    "📖 Read educational stories\n"
    "⭐ Track your progress\n\n"
    "Commands:\n"
    "/start - main menu\n"
    "/subjects - pick a subject\n"
    "/quiz - start a quiz\n"
    "/stories - read stories\n"
    "/progress - see your progress\n"
    "/settings - your preferences\n"
    "/parent - parent info\n\n"
    "Just tap a button below to begin!"
)


async def _send_main_menu(message: Message) -> None:
    await message.answer(WELCOME if "Hello" not in (message.text or "") else "Welcome back! 🌟", reply_markup=main_menu())


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await _send_main_menu(message)


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP, reply_markup=main_menu())


@router.callback_query(F.data == "menu:main")
async def cb_main_menu(callback: CallbackQuery) -> None:
    await callback.message.edit_text("What would you like to learn today? 🌟", reply_markup=main_menu())
    await callback.answer()


@router.callback_query(F.data == "subjects:list")
async def cb_subjects_list(callback: CallbackQuery, session: AsyncSession) -> None:
    subjects = await content_service.list_subjects(session)
    await callback.message.edit_text(
        "Choose a subject to learn: 📚", reply_markup=subject_keyboard(subjects)
    )
    await callback.answer()


@router.callback_query(F.data.startswith("subject:"))
async def cb_subject(callback: CallbackQuery, session: AsyncSession) -> None:
    from app.bot.keyboards.keyboards import subject_menu

    slug = callback.data.split(":", 1)[1]
    subject = await content_service.get_subject_by_slug(session, slug)
    if subject is None:
        await callback.answer("Subject not found", show_alert=True)
        return
    await callback.message.edit_text(
        f"{subject.icon} *{esc(subject.name_en)}*\n\n{esc(subject.description_en or 'Start learning now!')}",
        reply_markup=subject_menu(subject),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("age:"))
async def cb_age_group(callback: CallbackQuery, learner, session: AsyncSession) -> None:
    group = AgeGroup(callback.data.split(":", 1)[1])
    await user_service.update_age_group(session, learner, group)
    await session.commit()
    await callback.message.edit_text(
        f"Great choice! {AGE_GROUP_LABELS[group]}\n\n{WELCOME}",
        reply_markup=main_menu(),
    )
    await callback.answer("Welcome aboard! 🎉")


@router.callback_query(F.data == "onboarding:age")
async def cb_onboarding_age(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(Onboarding.choose_age_group)
    await callback.message.answer("How old are you? Pick your age group:", reply_markup=age_group_keyboard())
    await callback.answer()
