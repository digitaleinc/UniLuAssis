from typing import Any, Dict, List
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardMarkup


class UserKeyboards:
    @staticmethod
    def menu() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.button(text="🤴 Para - now", callback_data="schedule_now")
        builder.button(text="📅 Today", callback_data="schedule_today")
        builder.button(text="🗓 Weekly", callback_data="schedule_week")
        builder.button(text="⚙️ Load schedule", callback_data="import_schedule")
        builder.button(text="🛠 Settings", callback_data="settings_main")
        builder.button(text="💬 Docs", url="https://google.com")
        builder.adjust(1)
        return builder.as_markup()

    @staticmethod
    def schedule_change(choosen: int) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        if choosen == 1:
            builder.button(text="✅ Current", callback_data="empty")
            builder.button(text="Next", callback_data="schedule_next")
            builder.button(text="Today", callback_data="schedule_today")
            builder.button(text="Week", callback_data="schedule_week")
        elif choosen == 4:
            builder.button(text="Current", callback_data="schedule_now")
            builder.button(text="✅ Next", callback_data="empty")
            builder.button(text="Today", callback_data="schedule_today")
            builder.button(text="Week", callback_data="schedule_week")
        elif choosen == 2:
            builder.button(text="Current", callback_data="schedule_now")
            builder.button(text="Next", callback_data="schedule_next")
            builder.button(text="✅ Today", callback_data="empty")
            builder.button(text="Week", callback_data="schedule_week")
        elif choosen == 3:
            builder.button(text="Current", callback_data="schedule_now")
            builder.button(text="Next", callback_data="schedule_next")
            builder.button(text="Today", callback_data="schedule_today")
            builder.button(text="✅ Week", callback_data="empty")

        builder.button(text="« Back", callback_data="back")
        builder.adjust(2, 1, 1, 1)
        return builder.as_markup()

    @staticmethod
    def settings_menu(settings: Dict[str, Any]) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        tz = settings.get("timezone", "Europe/Luxembourg")
        notif_enabled = settings.get("notifications_enabled", True)
        notify_mins = settings.get("notify_before_minutes", 15)

        notif_text = "🔔 Notifications: ON" if notif_enabled else "🔕 Notifications: OFF"
        builder.button(text=notif_text, callback_data="settings_toggle_notif")
        builder.button(text=f"⏰ Alert: {notify_mins}m before", callback_data="settings_notify_time")
        builder.button(text=f"🌍 Timezone: {tz}", callback_data="settings_timezone")
        builder.button(text="👥 Group Selection", callback_data="settings_groups")
        builder.button(text="📚 Courses Details", callback_data="settings_courses")
        builder.button(text="🗑 Clear Schedule", callback_data="settings_clear_confirm")
        builder.button(text="« Back", callback_data="back")
        builder.adjust(1)
        return builder.as_markup()

    @staticmethod
    def timezone_selection(current_tz: str) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        timezones = [
            ("Europe/Luxembourg", "Luxembourg (UTC+1/+2)"),
            ("Europe/Kyiv", "Kyiv (UTC+2/+3)"),
            ("Europe/Paris", "Paris (UTC+1/+2)"),
            ("Europe/London", "London (UTC+0/+1)"),
            ("UTC", "UTC (UTC+0)"),
        ]
        for tz_id, label in timezones:
            check = "✅ " if current_tz == tz_id else ""
            builder.button(text=f"{check}{label}", callback_data=f"set_tz_{tz_id}")
        builder.button(text="« Back to Settings", callback_data="settings_main")
        builder.adjust(1)
        return builder.as_markup()

    @staticmethod
    def notify_time_selection(current_mins: int) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        options = [5, 10, 15, 20, 30, 45, 60]
        for m in options:
            check = "✅ " if current_mins == m else ""
            builder.button(text=f"{check}{m} min", callback_data=f"set_nt_{m}")
        builder.button(text="« Back to Settings", callback_data="settings_main")
        builder.adjust(2, 2, 2, 1, 1)
        return builder.as_markup()

    @staticmethod
    def groups_menu(courses_meta: Dict[str, Dict[str, Any]], user_groups: Dict[str, str]) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        # Only show courses that actually have groups division
        has_divisions = False
        for cid, meta in sorted(courses_meta.items(), key=lambda x: x[1]["name"]):
            if meta.get("groups") and len(meta["groups"]) > 1:
                has_divisions = True
                selected = user_groups.get(cid, "All")
                btn_text = f"{meta['name']} ➔ [{selected}]"
                builder.button(text=btn_text, callback_data=f"grp_pick_{cid}")

        builder.button(text="« Back to Settings", callback_data="settings_main")
        builder.adjust(1)
        return builder.as_markup()

    @staticmethod
    def group_picker(course_id: str, course_name: str, available_groups: List[str], current_choice: str) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        check_all = "✅ " if current_choice == "All" else ""
        builder.button(text=f"{check_all}All Groups", callback_data=f"grp_set_{course_id}_ALL")

        for g in available_groups:
            check = "✅ " if current_choice == g else ""
            builder.button(text=f"{check}{g}", callback_data=f"grp_set_{course_id}_{g}")

        builder.button(text="« Back to Groups", callback_data="settings_groups")
        builder.adjust(1)
        return builder.as_markup()

    @staticmethod
    def courses_details_menu(courses_meta: Dict[str, Dict[str, Any]]) -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        for cid, meta in sorted(courses_meta.items(), key=lambda x: x[1]["name"]):
            has_code = bool(meta.get("code"))
            status_icon = "✅" if has_code else "❌"
            code_label = f" ({meta['code']})" if has_code else ""
            btn_text = f"{status_icon} {meta['name']}{code_label}"
            builder.button(text=btn_text, callback_data=f"crs_code_{cid}")

        builder.button(text="« Back to Settings", callback_data="settings_main")
        builder.adjust(1)
        return builder.as_markup()

    @staticmethod
    def clear_confirm() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.button(text="⚠️ Yes, delete all schedule", callback_data="settings_clear_action")
        builder.button(text="« Cancel", callback_data="settings_main")
        builder.adjust(1)
        return builder.as_markup()

    @staticmethod
    def back_to_settings() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.button(text="« Back to Settings", callback_data="settings_main")
        return builder.as_markup()

    @staticmethod
    def back() -> InlineKeyboardMarkup:
        builder = InlineKeyboardBuilder()
        builder.button(text="« Back", callback_data="back")
        return builder.as_markup()
