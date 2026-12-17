import io
from datetime import datetime, timedelta

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, FSInputFile
from aiogram.fsm.context import FSMContext

from states.states import LoadSchedule
from keyboards.inline import UserKeyboards
from config import OFFSET
import utils.db as db
from utils.parser import parse_schedule_ics
from utils.pics import get_room_picture_path
from utils.formatters import (
    format_today_schedule,
    format_week_schedule,
    format_current_para,
    format_next_para,
)

schedule_router = Router()


@schedule_router.callback_query(F.data == "schedule_now")
async def schedule_now(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Para now")

    now = datetime.now(OFFSET)
    user_id = callback.from_user.id
    user = await db.get_user(user_id)
    user_courses = user.get("courses", {}) if user else {}

    current_para = await db.get_current_para(user_id=user_id, current_dt=now)

    await callback.message.delete()
    if current_para:
        text = format_current_para(current_para, now, user_courses)
        pic_path = get_room_picture_path(current_para.get("room"))
        if pic_path:
            photo = FSInputFile(str(pic_path))
            await callback.message.answer_photo(
                photo=photo,
                caption=text,
                reply_markup=UserKeyboards.schedule_change(choosen=1)
            )
        else:
            await callback.message.answer(
                text,
                reply_markup=UserKeyboards.schedule_change(choosen=1)
            )
    else:
        await callback.message.answer(
            "<b>There's no para for now, go get a tea <i>(or coffee)</i> ☕</b>",
            reply_markup=UserKeyboards.schedule_change(choosen=1)
        )

    await state.clear()


@schedule_router.callback_query(F.data == "schedule_next")
async def schedule_next(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Next para")

    now = datetime.now(OFFSET)
    user_id = callback.from_user.id
    user = await db.get_user(user_id)
    user_courses = user.get("courses", {}) if user else {}

    next_para = await db.get_next_para(user_id=user_id, current_dt=now)

    await callback.message.delete()
    if next_para:
        text = format_next_para(next_para, now, user_courses)
        pic_path = get_room_picture_path(next_para.get("room"))
        if pic_path:
            photo = FSInputFile(str(pic_path))
            await callback.message.answer_photo(
                photo=photo,
                caption=text,
                reply_markup=UserKeyboards.schedule_change(choosen=4)
            )
        else:
            await callback.message.answer(
                text,
                reply_markup=UserKeyboards.schedule_change(choosen=4)
            )
    else:
        await callback.message.answer(
            "<b>No upcoming para found in your schedule 🎉</b>",
            reply_markup=UserKeyboards.schedule_change(choosen=4)
        )

    await state.clear()


@schedule_router.callback_query(F.data == "schedule_today")
async def schedule_today(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Today")

    now = datetime.now(OFFSET)
    user_id = callback.from_user.id
    user = await db.get_user(user_id)
    user_courses = user.get("courses", {}) if user else {}

    today_items = await db.get_day_schedule(user_id=user_id, target_date=now.date())

    await callback.message.delete()
    text = format_today_schedule(now.date(), today_items, user_courses)
    await callback.message.answer(
        text,
        reply_markup=UserKeyboards.schedule_change(choosen=2)
    )
    await state.clear()


@schedule_router.callback_query(F.data == "schedule_week")
async def schedule_week(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Week")

    now = datetime.now(OFFSET)
    user_id = callback.from_user.id
    user = await db.get_user(user_id)
    user_courses = user.get("courses", {}) if user else {}

    # Compute Monday and Sunday of current week
    start_of_week = (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_week = (start_of_week + timedelta(days=6)).replace(hour=23, minute=59, second=59, microsecond=999999)

    week_items = await db.get_week_schedule(user_id, start_of_week, end_of_week)

    await callback.message.delete()
    text = format_week_schedule(start_of_week.date(), end_of_week.date(), week_items, user_courses)
    await callback.message.answer(
        text,
        reply_markup=UserKeyboards.schedule_change(choosen=3)
    )
    await state.clear()


@schedule_router.callback_query(F.data == "import_schedule")
async def start_import(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer("Send schedule")
    await callback.message.delete()
    temp_msg = await callback.message.answer(
        'Please send your <b>.ics</b> calendar file downloaded from '
        '<a href="https://inscription.uni.lu/Inscriptions/Student/GuichetEtudiant/Agenda">university portal</a>',
        reply_markup=UserKeyboards.back()
    )
    await state.update_data(temp_msg_id=temp_msg.message_id)
    await state.set_state(LoadSchedule.schedule)


@schedule_router.message(LoadSchedule.schedule)
async def finish_import(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    try:
        await bot.delete_message(message.from_user.id, data["temp_msg_id"])
    except Exception:
        pass

    user_id = message.from_user.id
    await db.upsert_user(
        user_id=user_id,
        username=message.from_user.username,
        first_name=message.from_user.first_name
    )

    if not message.document:
        try:
            await message.delete()
        except Exception:
            pass
        await message.answer(
            "❌ Please upload your calendar as a <b>.ics</b> file document.",
            reply_markup=UserKeyboards.back()
        )
        return

    file_name = (message.document.file_name or "").lower()
    if not file_name.endswith(".ics"):
        try:
            await message.delete()
        except Exception:
            pass
        await message.answer(
            "❌ Invalid file format. Only <b>.ics</b> calendar files are accepted.",
            reply_markup=UserKeyboards.back()
        )
        return

    file_bytes = io.BytesIO()
    await bot.download(message.document.file_id, destination=file_bytes)
    raw_content = file_bytes.getvalue()

    try:
        parsed_events = parse_schedule_ics(raw_content)
    except Exception:
        try:
            await message.delete()
        except Exception:
            pass
        await message.answer(
            "❌ Could not read the <b>.ics</b> file. Please make sure it is a valid calendar file.",
            reply_markup=UserKeyboards.back()
        )
        return

    if not parsed_events:
        try:
            await message.delete()
        except Exception:
            pass
        await message.answer(
            "⚠️ No classes or events found in the uploaded calendar.",
            reply_markup=UserKeyboards.back()
        )
        return

    # Save to MongoDB with bounding-window overwrite
    inserted_count = await db.save_schedule_events(user_id=user_id, events=parsed_events)

    min_start = min(ev["start"] for ev in parsed_events)
    max_end = max(ev["end"] for ev in parsed_events)

    min_str = min_start.strftime("%d.%m.%Y")
    max_str = max_end.strftime("%d.%m.%Y")

    await state.clear()
    try:
        await message.delete()
    except Exception:
        pass
    await message.answer(
        f"✅ <b>Schedule successfully updated!</b>\n\n"
        f"📅 Date range: <code>{min_str} – {max_str}</code>\n"
        f"📌 Total sessions saved: <b>{inserted_count}</b>\n\n"
        f"💡 <i>Tip: Visit <b>🛠 Settings ➔ 👥 Group Selection</b> if you have multiple lab/tutorial groups.</i>",
        reply_markup=UserKeyboards.back()
    )
