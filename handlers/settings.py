from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message
from aiogram.fsm.context import FSMContext

from keyboards.inline import UserKeyboards
from states.states import CourseSettings
import utils.db as db

settings_router = Router()


@settings_router.callback_query(F.data == "settings_main")
async def show_settings_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer("Settings")
    user = await db.get_user(callback.from_user.id)
    settings = user.get("settings", {}) if user else {}

    await callback.message.delete()
    await callback.message.answer(
        "⚙️ <b>Settings & Preferences</b>\n\n"
        "Configure notifications, timezone, groups, and course details.",
        reply_markup=UserKeyboards.settings_menu(settings)
    )


@settings_router.callback_query(F.data == "settings_toggle_notif")
async def toggle_notifications(callback: CallbackQuery):
    user = await db.get_user(callback.from_user.id)
    settings = user.get("settings", {}) if user else {}
    current_status = settings.get("notifications_enabled", True)
    new_status = not current_status

    await db.update_user_settings(callback.from_user.id, {"notifications_enabled": new_status})
    settings["notifications_enabled"] = new_status

    await callback.answer(f"Notifications: {'ON' if new_status else 'OFF'}")
    await callback.message.edit_reply_markup(
        reply_markup=UserKeyboards.settings_menu(settings)
    )


@settings_router.callback_query(F.data == "settings_timezone")
async def settings_timezone(callback: CallbackQuery):
    await callback.answer()
    user = await db.get_user(callback.from_user.id)
    settings = user.get("settings", {}) if user else {}
    current_tz = settings.get("timezone", "Europe/Luxembourg")

    await callback.message.delete()
    await callback.message.answer(
        "🌍 <b>Select your timezone:</b>",
        reply_markup=UserKeyboards.timezone_selection(current_tz)
    )


@settings_router.callback_query(F.data.startswith("set_tz_"))
async def set_timezone(callback: CallbackQuery):
    tz = callback.data.removeprefix("set_tz_")
    await db.update_user_settings(callback.from_user.id, {"timezone": tz})
    await callback.answer(f"Timezone set to {tz}")

    user = await db.get_user(callback.from_user.id)
    settings = user.get("settings", {}) if user else {}
    await callback.message.delete()
    await callback.message.answer(
        "⚙️ <b>Settings & Preferences</b>",
        reply_markup=UserKeyboards.settings_menu(settings)
    )


@settings_router.callback_query(F.data == "settings_notify_time")
async def settings_notify_time(callback: CallbackQuery):
    await callback.answer()
    user = await db.get_user(callback.from_user.id)
    settings = user.get("settings", {}) if user else {}
    current_mins = settings.get("notify_before_minutes", 15)

    await callback.message.delete()
    await callback.message.answer(
        "⏰ <b>How many minutes before class should we notify you?</b>",
        reply_markup=UserKeyboards.notify_time_selection(current_mins)
    )


@settings_router.callback_query(F.data.startswith("set_nt_"))
async def set_notify_time(callback: CallbackQuery):
    mins = int(callback.data.removeprefix("set_nt_"))
    await db.update_user_settings(callback.from_user.id, {"notify_before_minutes": mins})
    await callback.answer(f"Alert set to {mins} min before")

    user = await db.get_user(callback.from_user.id)
    settings = user.get("settings", {}) if user else {}
    await callback.message.delete()
    await callback.message.answer(
        "⚙️ <b>Settings & Preferences</b>",
        reply_markup=UserKeyboards.settings_menu(settings)
    )


@settings_router.callback_query(F.data == "settings_groups")
async def settings_groups(callback: CallbackQuery):
    await callback.answer()
    user_id = callback.from_user.id
    courses_meta = await db.get_user_courses_meta(user_id)
    user = await db.get_user(user_id)
    user_groups = user.get("groups", {}) if user else {}

    has_divisions = any(meta.get("groups") and len(meta["groups"]) > 1 for meta in courses_meta.values())

    await callback.message.delete()
    if not courses_meta:
        await callback.message.answer(
            "⚠️ You haven't imported any schedule yet. Please load your calendar first.",
            reply_markup=UserKeyboards.back_to_settings()
        )
        return

    if not has_divisions:
        await callback.message.answer(
            "ℹ️ None of your imported courses have group divisions (TD/TP groups).",
            reply_markup=UserKeyboards.back_to_settings()
        )
        return

    await callback.message.answer(
        "👥 <b>Group Selection</b>\n\n"
        "Tap a course to filter only your assigned group (e.g. Group 1, Group 2):",
        reply_markup=UserKeyboards.groups_menu(courses_meta, user_groups)
    )


@settings_router.callback_query(F.data.startswith("grp_pick_"))
async def pick_course_group(callback: CallbackQuery):
    await callback.answer()
    course_id = callback.data.removeprefix("grp_pick_")
    user_id = callback.from_user.id
    courses_meta = await db.get_user_courses_meta(user_id)
    user = await db.get_user(user_id)
    user_groups = user.get("groups", {}) if user else {}

    course_data = courses_meta.get(course_id)
    if not course_data:
        await callback.answer("Course not found", show_alert=True)
        return

    current_choice = user_groups.get(course_id, "All")
    await callback.message.delete()
    await callback.message.answer(
        f"👥 Select your group for <b>{course_data['name']}</b>:",
        reply_markup=UserKeyboards.group_picker(
            course_id=course_id,
            course_name=course_data["name"],
            available_groups=course_data["groups"],
            current_choice=current_choice
        )
    )


@settings_router.callback_query(F.data.startswith("grp_set_"))
async def set_course_group(callback: CallbackQuery):
    parts = callback.data.split("_")
    course_id = parts[2]
    chosen_grp = parts[3]

    user_id = callback.from_user.id
    if chosen_grp == "ALL":
        await db.set_user_group(user_id, course_id, None)
        await callback.answer("Reset to all groups")
    else:
        await db.set_user_group(user_id, course_id, chosen_grp)
        await callback.answer(f"Selected {chosen_grp}")

    courses_meta = await db.get_user_courses_meta(user_id)
    user = await db.get_user(user_id)
    user_groups = user.get("groups", {}) if user else {}

    await callback.message.delete()
    await callback.message.answer(
        "👥 <b>Group Selection</b>\n\n"
        "Tap a course to filter only your assigned group:",
        reply_markup=UserKeyboards.groups_menu(courses_meta, user_groups)
    )


@settings_router.callback_query(F.data == "settings_courses")
async def settings_courses(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.answer()
    user_id = callback.from_user.id
    courses_meta = await db.get_user_courses_meta(user_id)

    await callback.message.delete()
    if not courses_meta:
        await callback.message.answer(
            "⚠️ You haven't imported any schedule yet. Please load your calendar first.",
            reply_markup=UserKeyboards.back_to_settings()
        )
        return

    await callback.message.answer(
        "📚 <b>Courses Details</b>\n\n"
        "✅ = Course code configured\n"
        "❌ = Course code missing\n\n"
        "Tap a course to add or update its official university code (e.g. <code>F1_BAINFOR-59</code>):",
        reply_markup=UserKeyboards.courses_details_menu(courses_meta)
    )


@settings_router.callback_query(F.data.startswith("crs_code_"))
async def prompt_course_code(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    course_id = callback.data.removeprefix("crs_code_")
    user_id = callback.from_user.id
    courses_meta = await db.get_user_courses_meta(user_id)
    course_data = courses_meta.get(course_id)

    if not course_data:
        await callback.answer("Course not found", show_alert=True)
        return

    await state.update_data(editing_course_id=course_id, course_name=course_data["name"])
    await state.set_state(CourseSettings.waiting_for_code)

    curr_code = course_data.get("code") or "None"
    await callback.message.delete()
    prompt_msg = await callback.message.answer(
        f"✏️ <b>Enter Course Code for:</b>\n"
        f"<b>{course_data['name']}</b>\n\n"
        f"Current code: <code>{curr_code}</code>\n\n"
        f"Send the course code (e.g. <code>F1_BAINFOR-59</code>) or send <code>-</code> to clear:",
        reply_markup=UserKeyboards.back_to_settings()
    )
    await state.update_data(
        editing_course_id=course_id,
        course_name=course_data["name"],
        prompt_msg_id=prompt_msg.message_id
    )


@settings_router.message(CourseSettings.waiting_for_code)
async def save_course_code(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    course_id = data.get("editing_course_id")
    course_name = data.get("course_name", "Course")
    prompt_msg_id = data.get("prompt_msg_id")

    # Delete previous bot prompt message if available
    if prompt_msg_id:
        try:
            await bot.delete_message(message.from_user.id, prompt_msg_id)
        except Exception:
            pass

    # Delete user's message containing the entered code
    try:
        await message.delete()
    except Exception:
        pass

    new_code = message.text.strip() if message.text else ""

    if new_code == "-":
        await db.set_user_course_code(message.from_user.id, course_id, "")
        confirm_text = f"🗑 Cleared course code for <b>{course_name}</b>."
    else:
        await db.set_user_course_code(message.from_user.id, course_id, new_code)
        confirm_text = f"✅ Course code for <b>{course_name}</b> set to <code>{new_code}</code>."

    await state.clear()
    courses_meta = await db.get_user_courses_meta(message.from_user.id)
    await message.answer(
        confirm_text + "\n\n📚 <b>Courses Details</b>:",
        reply_markup=UserKeyboards.courses_details_menu(courses_meta)
    )


@settings_router.callback_query(F.data == "settings_clear_confirm")
async def settings_clear_confirm(callback: CallbackQuery):
    await callback.answer()
    await callback.message.delete()
    await callback.message.answer(
        "⚠️ <b>Are you sure you want to delete your entire schedule?</b>\n\n"
        "This will remove all saved classes, events, and group choices from the database.",
        reply_markup=UserKeyboards.clear_confirm()
    )


@settings_router.callback_query(F.data == "settings_clear_action")
async def settings_clear_action(callback: CallbackQuery):
    await db.clear_user_schedule(callback.from_user.id)
    await callback.answer("Schedule cleared!", show_alert=True)
    user = await db.get_user(callback.from_user.id)
    settings = user.get("settings", {}) if user else {}
    await callback.message.delete()
    await callback.message.answer(
        "🗑 <b>Your schedule and group choices have been wiped from the database.</b>",
        reply_markup=UserKeyboards.settings_menu(settings)
    )
