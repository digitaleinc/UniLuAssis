from datetime import datetime
from typing import Any, Dict, List, Optional

TYPE_EMOJIS = {
    "CM": "🔵",
    "TD": "🟢",
    "TP": "🟣",
    "EV": "🟠",
}

DAY_EMOJIS = {
    0: "🟥",
    1: "🟧",
    2: "🟨",
    3: "🟩",
    4: "🟪",
    5: "🟦",
    6: "⬜",
}


def get_course_display_info(item: Dict[str, Any], user_courses: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """
    Retrieves course title and optional custom user code from item and user courses.
    Never shows raw ID like 0011C4101 in place of title if a title exists.
    """
    course_id = item.get("id_cours")
    user_courses = user_courses or {}

    # Prefer title extracted from calendar, fallback to user courses record, fallback to raw course_id
    title = item.get("title") or user_courses.get(course_id, {}).get("name") or (f"Course {course_id}" if course_id else "Special Event")

    # Code is only present if user manually configured it or if saved in user_courses
    code = user_courses.get(course_id, {}).get("code") if course_id else None

    group = item.get("group")
    session_type = item.get("type", "CM")
    emoji = TYPE_EMOJIS.get(session_type, "🔵")

    b_abbr = item.get("building_abbreviation") or item.get("building") or "MSA"
    room = item.get("room") or "N/A"
    location_str = f"{b_abbr} ({room})" if room != "N/A" else b_abbr

    return {
        "title": title,
        "code": code,
        "group": group,
        "type": session_type,
        "emoji": emoji,
        "location": location_str,
    }


def format_today_schedule(target_date: datetime.date, items: List[Dict[str, Any]], user_courses: Optional[Dict[str, Any]] = None) -> str:
    day_name = target_date.strftime("%A")
    formatted_date = target_date.strftime("%d.%m.%y")
    header = f"📖 <b>Schedule | Today | {day_name} ({formatted_date})</b>\n\n"

    if not items:
        return header + "<i>No classes scheduled for today! Enjoy your free time ☕</i>"

    blocks = []
    for item in items:
        start_str = item["start"].strftime("%-H:%M")
        end_str = item["end"].strftime("%-H:%M")
        info = get_course_display_info(item, user_courses)

        title_core = f"<b>{info['title']}</b>"
        if info["code"]:
            title_core += f" <i>({info['code']})</i>"
        if info["group"]:
            title_core += f" • <i>{info['group']}</i>"

        block = (
            f"<code>{start_str} - {end_str}</code>\n"
            f"{info['emoji']} {title_core} | {info['location']}"
        )
        blocks.append(block)

    return header + "\n\n".join(blocks)


def format_week_schedule(start_of_week: datetime.date, end_of_week: datetime.date, items: List[Dict[str, Any]], user_courses: Optional[Dict[str, Any]] = None) -> str:
    start_label = start_of_week.strftime("%b %-d")
    end_label = end_of_week.strftime("%-d") if start_of_week.month == end_of_week.month else end_of_week.strftime("%b %-d")
    header = f"📖 <b>Schedule | Week | {start_label} – {end_label}</b>\n\n"

    if not items:
        return header + "<i>No classes scheduled for this week!</i>"

    days_dict: Dict[int, List[Dict[str, Any]]] = {}
    for item in items:
        w = item["start"].date().weekday()
        days_dict.setdefault(w, []).append(item)

    day_sections = []
    for day_idx in range(7):
        if day_idx not in days_dict:
            continue

        day_items = days_dict[day_idx]
        first_date = day_items[0]["start"].date()
        day_name = first_date.strftime("%A")
        day_emoji = DAY_EMOJIS.get(day_idx, "▫️")

        lines = [f"{day_emoji} <b>{day_name}</b>\n"]
        for item in day_items:
            start_str = item["start"].strftime("%H:%M")
            end_str = item["end"].strftime("%H:%M")
            info = get_course_display_info(item, user_courses)

            title_core = f"<b>{info['title']}</b>"
            if info["code"]:
                title_core += f" <i>({info['code']})</i>"
            if info["group"]:
                title_core += f" • <i>{info['group']}</i>"

            lines.append(f"<code>{start_str}-{end_str}</code>\n{info['emoji']} {title_core} | {info['location']}")

        day_sections.append("\n".join(lines))

    return header + "\n\n".join(day_sections)


def format_current_para(current_para: Dict[str, Any], now: datetime, user_courses: Optional[Dict[str, Any]] = None) -> str:
    info = get_course_display_info(current_para, user_courses)
    start_dt = current_para["start"]
    end_dt = current_para["end"]

    time_slot = f"{start_dt.strftime('%H:%M')} - {end_dt.strftime('%H:%M')}"
    time_left = "{}h {}m".format(
        *divmod(max(0, int((end_dt - now).total_seconds())) // 60, 60)
    ).removeprefix("0h ")

    code_str = f" <i>({info['code']})</i>" if info["code"] else ""
    group_str = f" • <i>{info['group']}</i>" if info["group"] else ""

    return (
        f"<b>Current para</b>\n\n"
        f"{info['emoji']} <b>{info['title']}</b>{code_str}{group_str}\n\n"
        f"⏰ Time: <code>{time_slot}</code> <i>({time_left} left)</i>\n"
        f"📍 Location: <b>{info['location']}</b>\n\n"
        f"🏷️ Type: <b>{info['type']}</b>"
    )


def format_next_para(next_para: Dict[str, Any], now: datetime, user_courses: Optional[Dict[str, Any]] = None) -> str:
    info = get_course_display_info(next_para, user_courses)
    start_dt = next_para["start"]
    end_dt = next_para["end"]

    time_slot = f"{start_dt.strftime('%H:%M')} - {end_dt.strftime('%H:%M')}"
    day_name = start_dt.strftime("%A")
    date_str = start_dt.strftime("%d.%m.%y")

    starts_in = "{}h {}m".format(
        *divmod(max(0, int((start_dt - now).total_seconds())) // 60, 60)
    ).removeprefix("0h ")

    code_str = f" <i>({info['code']})</i>" if info["code"] else ""
    group_str = f" • <i>{info['group']}</i>" if info["group"] else ""

    return (
        f"<b>Next para</b>\n\n"
        f"{info['emoji']} <b>{info['title']}</b>{code_str}{group_str}\n\n"
        f"📅 Date: <b>{day_name} ({date_str})</b>\n"
        f"⏰ Time: <code>{time_slot}</code> <i>(in {starts_in})</i>\n"
        f"📍 Location: <b>{info['location']}</b>\n\n"
        f"🏷️ Type: <b>{info['type']}</b>"
    )
