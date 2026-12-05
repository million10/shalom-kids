from aiogram import F, Router
from aiogram.types import CallbackQuery

router = Router(name="misc")


@router.callback_query(F.data == "subjects:back")
async def cb_back(callback: CallbackQuery) -> None:
    from app.bot.keyboards.keyboards import main_menu

    await callback.message.edit_text("What would you like to learn today? 🌟", reply_markup=main_menu())
    await callback.answer()
