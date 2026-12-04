from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.utils import esc
from app.services import parent_service, quiz_service, user_service

router = Router(name="parent")


@router.message(Command("parent"))
async def cmd_parent(message: Message, db_user, session: AsyncSession) -> None:
    parent = await user_service.get_parent_account(session, db_user.id)
    if parent is None:
        await user_service.make_parent(session, db_user, full_name=message.from_user.full_name)
        await session.commit()
    await message.answer(
        "👨‍👩‍👧 *Parent Area*\n\n"
        "To link your child's account:\n"
        "1. Ask your child to send /linkcode in the bot\n"
        "2. They will get a code — send it here as:\n"
        "   `/parentlink ABC123`\n\n"
        "Then use `/childprogress` to see their learning stats."
    )


@router.message(Command("linkcode"))
async def cmd_linkcode(message: Message, learner, session: AsyncSession) -> None:
    rel = await parent_service.create_link_code(session, learner)
    await session.commit()
    await message.answer(
        f"🔗 *Your parent link code:* `{rel.link_code}`\n\n"
        "Share this code with your parent. They will send `/parentlink "
        f"{rel.link_code}` to connect your account.\n\n"
        "Never share this code with strangers!"
    )


@router.message(Command("parentlink"))
async def cmd_parentlink(message: Message, db_user, session: AsyncSession) -> None:
    parts = (message.text or "").split()
    if len(parts) < 2:
        await message.answer("Usage: `/parentlink CODE`")
        return
    code = parts[1].strip().upper()

    parent = await user_service.get_parent_account(session, db_user.id)
    if parent is None:
        parent = await user_service.make_parent(session, db_user, full_name=message.from_user.full_name)
        await session.commit()

    learner = await parent_service.approve_link(session, parent, code)
    if learner is None:
        await message.answer("❌ That code is invalid or already used. Ask your child for a new one.")
        return
    await session.commit()
    await message.answer(
        f"✅ Linked! You can now follow *{esc(learner.display_name)}*'s learning.\n"
        "Use `/childprogress` to see their stats."
    )


@router.message(Command("childprogress"))
async def cmd_childprogress(message: Message, db_user, session: AsyncSession) -> None:
    parent = await user_service.get_parent_account(session, db_user.id)
    if parent is None:
        await message.answer("Please send /parent first to set up your parent account.")
        return
    children = await parent_service.linked_children(session, parent)
    if not children:
        await message.answer("No linked children yet. Use `/parentlink CODE` with the code your child generated.")
        return
    for child in children:
        stats = await quiz_service.learner_stats(session, child)
        await message.answer(
            f"👶 *{esc(child.display_name)}*\n"
            f"⭐ Stars: {stats['stars']} | Level: {stats['level']}\n"
            f"Quizzes: {stats['quizzes_taken']} | Lessons: {stats['lessons_completed']}\n"
            f"Avg score: {stats['average_score']}%\n"
            f"Today: {stats['stars_today']}/{stats['daily_goal']} ⭐ goal"
        )
