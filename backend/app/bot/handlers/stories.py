import uuid

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.keyboards import stories_keyboard, story_actions
from app.bot.utils import esc
from app.services import content_service

router = Router(name="stories")


@router.message(Command("stories"))
async def cmd_stories(message: Message, learner, session: AsyncSession) -> None:
    stories = await content_service.list_stories(session, learner.age_group)
    if not stories:
        await message.answer("No stories available yet — check back soon! 📖")
        return
    await message.answer("Pick a story to read: 📚", reply_markup=stories_keyboard(stories))


@router.callback_query(F.data == "stories:list")
async def cb_stories_list(callback: CallbackQuery, learner, session: AsyncSession) -> None:
    stories = await content_service.list_stories(session, learner.age_group)
    if not stories:
        await callback.message.edit_text("No stories available yet!")
        await callback.answer()
        return
    await callback.message.edit_text("Pick a story to read: 📚", reply_markup=stories_keyboard(stories))
    await callback.answer()


@router.callback_query(F.data.startswith("story:view:"))
async def cb_story_view(callback: CallbackQuery, learner, session: AsyncSession) -> None:
    story_id = uuid.UUID(callback.data.rsplit(":", 1)[1])
    story = await content_service.get_story(session, story_id)
    if story is None:
        await callback.answer("Story not found", show_alert=True)
        return
    content = story.content_am if learner.preferred_language == "am" else story.content_en
    title = story.title_am if learner.preferred_language == "am" else story.title_en
    moral = story.moral_am if learner.preferred_language == "am" else story.moral_en
    text = f"📖 *{esc(title)}*\n\n{esc(content)}"
    if moral:
        text += f"\n\n💡 *Lesson:* {esc(moral)}"
    await callback.message.edit_text(text, reply_markup=story_actions(story.id))
    await callback.answer()


@router.callback_query(F.data.startswith("story:done:"))
async def cb_story_done(
    callback: CallbackQuery, learner, session: AsyncSession
) -> None:
    learner.stars += 3
    await session.commit()
    await callback.message.edit_text(
        "🌟 You earned 3 stars for reading! Keep exploring stories! 📖",
        reply_markup=story_actions(uuid.UUID(callback.data.rsplit(":", 1)[1])),
    )
    await callback.answer("Well done!")
