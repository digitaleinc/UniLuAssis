from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from keyboards.inline import UserKeyboards
import utils.db as db

user_router = Router()


WELCOME_MESSAGE = (
    "📖 <b>Welcome to UniLu Schedule Bot</b>\n\n"
    "Your pocket assistant for classes, schedules, and notifications at the University of Luxembourg.\n\n"
    "<b>🎨 Color Guide:</b>\n"
    "🔵 <b>Course (CM)</b> — Lecture\n"
    "🟢 <b>Supervised work (TD)</b> — Tutorial / Exercise\n"
    "🟣 <b>Practical session (TP)</b> — Lab\n"
    "🟠 <b>Event (EV)</b> — University / Special event\n\n"
    "💡 <i>Created by a student for students to make campus life easier.</i>"
)


@user_router.message(Command("start"))
@user_router.message(Command("Меню", prefix=""))
async def start_command(message: Message, state: FSMContext):
    user = message.from_user
    if user:
        await db.upsert_user(
            user_id=user.id,
            username=user.username,
            first_name=user.first_name
        )

    await message.answer(WELCOME_MESSAGE, reply_markup=UserKeyboards.menu())
    await state.clear()


@user_router.callback_query(F.data == "back")
async def back_handle(callback: CallbackQuery, state: FSMContext):
    await callback.answer("🎲 UniLu")
    await callback.message.delete()
    await callback.message.answer(WELCOME_MESSAGE, reply_markup=UserKeyboards.menu())
    await state.clear()


@user_router.callback_query(F.data == "empty")
async def empty_handle(callback: CallbackQuery):
    await callback.answer("")
