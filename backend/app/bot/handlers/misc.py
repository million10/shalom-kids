from aiogram import F, Router
from aiogram.types import CallbackQuery

router = Router(name="misc")


@router.callback_query(F.data == "games:menu")
async def cb_games(callback: CallbackQuery) -> None:
    await callback.message.edit_text(
        "🎮 *Learning Games*\n\n"
        "Games are coming soon! For now, try:\n"
        "🧠 Quiz Challenge — test your knowledge\n"
        "📖 Story Time — read and learn\n\n"
        "Keep earning stars ⭐!"
    )
    await callback.answer()


@router.callback_query(F.data == "subjects:back")
async def cb_back(callback: CallbackQuery) -> None:
    from app.bot.keyboards.keyboards import main_menu

    await callback.message.edit_text("What would you like to learn today? 🌟", reply_markup=main_menu())
    await callback.answer()
