from datetime import datetime, time, timedelta, timezone
from typing import Any, Dict, List, Optional
from pymongo import AsyncMongoClient
from config import MONGO_URI, DB_NAME, OFFSET

client = AsyncMongoClient(MONGO_URI)
db = client[DB_NAME]
users_col = db["users"]
schedules_col = db["schedules"]


def to_utc(dt: datetime) -> datetime:
    """Ensure datetime is converted to UTC for consistent MongoDB storage & querying."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=OFFSET)
    return dt.astimezone(timezone.utc)


def from_utc(dt: datetime) -> datetime:
    """Ensure datetime retrieved from MongoDB has local application timezone."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(OFFSET)


def normalize_doc_dates(doc: Dict[str, Any]) -> Dict[str, Any]:
    if "start" in doc and isinstance(doc["start"], datetime):
        doc["start"] = from_utc(doc["start"])
    if "end" in doc and isinstance(doc["end"], datetime):
        doc["end"] = from_utc(doc["end"])
    return doc


async def init_db() -> None:
    """Verify DB connection and ensure necessary indexes exist."""
    await client.admin.command("ping")
    await schedules_col.create_index("events.start", name="idx_events_start")


async def upsert_user(user_id: int, username: Optional[str] = None, first_name: Optional[str] = None) -> None:
    now_utc = datetime.now(timezone.utc)
    await users_col.update_one(
        {"_id": user_id},
        {
            "$set": {
                "username": username,
                "first_name": first_name,
                "updated_at": now_utc,
            },
            "$setOnInsert": {
                "_id": user_id,
                "settings": {
                    "timezone": "Europe/Luxembourg",
                    "notifications_enabled": True,
                    "notify_before_minutes": 15
                },
                "groups": {},
                "courses": {},
                "created_at": now_utc,
            }
        },
        upsert=True
    )


async def get_user(user_id: int) -> Optional[Dict[str, Any]]:
    return await users_col.find_one({"_id": user_id})


async def update_user_settings(user_id: int, settings: Dict[str, Any]) -> None:
    update_fields = {f"settings.{k}": v for k, v in settings.items()}
    update_fields["updated_at"] = datetime.now(timezone.utc)
    await users_col.update_one({"_id": user_id}, {"$set": update_fields})


async def set_user_group(user_id: int, course_id: str, group: Optional[str]) -> None:
    now_utc = datetime.now(timezone.utc)
    if group is None:
        await users_col.update_one(
            {"_id": user_id},
            {
                "$unset": {f"groups.{course_id}": ""},
                "$set": {"updated_at": now_utc}
            }
        )
    else:
        await users_col.update_one(
            {"_id": user_id},
            {
                "$set": {
                    f"groups.{course_id}": group,
                    "updated_at": now_utc
                }
            }
        )


async def set_user_course_code(user_id: int, course_id: str, code: str) -> None:
    now_utc = datetime.now(timezone.utc)
    await users_col.update_one(
        {"_id": user_id},
        {
            "$set": {
                f"courses.{course_id}.code": code.strip(),
                "updated_at": now_utc
            }
        }
    )


async def save_schedule_events(user_id: int, events: List[Dict[str, Any]]) -> int:
    """
    Saves parsed events in the user's schedule document and updates user's course catalog.
    """
    if not events:
        return 0

    # Convert all event dates to UTC
    for ev in events:
        ev["start"] = to_utc(ev["start"])
        ev["end"] = to_utc(ev["end"])
        ev.pop("user_id", None)

    # Compute bounding window based on full calendar days in local time
    min_local = from_utc(min(ev["start"] for ev in events))
    max_local = from_utc(max(ev["end"] for ev in events))

    window_start = to_utc(datetime.combine(min_local.date(), time.min).replace(tzinfo=OFFSET))
    window_end = to_utc(datetime.combine(max_local.date(), time.max).replace(tzinfo=OFFSET))

    doc = await schedules_col.find_one({"_id": user_id})
    existing_events = doc.get("events", []) if doc else []

    preserved_events = [
        ev for ev in existing_events
        if not (window_start <= to_utc(ev["start"]) <= window_end)
    ]

    combined_events = preserved_events + events
    combined_events.sort(key=lambda x: x["start"])

    now_utc = datetime.now(timezone.utc)
    await schedules_col.update_one(
        {"_id": user_id},
        {
            "$set": {
                "events": combined_events,
                "updated_at": now_utc
            }
        },
        upsert=True
    )

    # Update known course titles in user's profile
    course_updates = {}
    for ev in combined_events:
        cid = ev.get("id_cours")
        title = ev.get("title")
        if cid and title:
            course_updates[f"courses.{cid}.name"] = title

    user_update: Dict[str, Any] = {
        "$set": {"last_schedule_sync": now_utc}
    }
    if course_updates:
        user_update["$set"].update(course_updates)

    await users_col.update_one({"_id": user_id}, user_update, upsert=True)
    return len(events)


async def clear_user_schedule(user_id: int) -> None:
    """Clears all schedule events for the user."""
    await schedules_col.delete_one({"_id": user_id})
    await users_col.update_one(
        {"_id": user_id},
        {
            "$set": {
                "groups": {},
                "courses": {},
                "updated_at": datetime.now(timezone.utc)
            },
            "$unset": {"last_schedule_sync": ""}
        }
    )


def should_include_event(ev: Dict[str, Any], user_groups: Dict[str, str]) -> bool:
    """
    Checks if this event matches user's chosen group for the course.
    If course has no group selected or event has no group (e.g. CM), it is included.
    """
    ev_group = ev.get("group")
    if not ev_group:
        return True

    course_id = ev.get("id_cours")
    if not course_id:
        return True

    selected_group = user_groups.get(course_id)
    if not selected_group:
        # User hasn't restricted to a group, so show it
        return True

    return ev_group.lower().strip() == selected_group.lower().strip()


async def get_current_para(user_id: int, current_dt: Optional[datetime] = None) -> Optional[Dict[str, Any]]:
    if current_dt is None:
        current_dt = datetime.now(OFFSET)
    current_utc = to_utc(current_dt)

    user = await get_user(user_id)
    user_groups = user.get("groups", {}) if user else {}

    doc = await schedules_col.find_one({"_id": user_id})
    if not doc or "events" not in doc:
        return None

    for ev in doc["events"]:
        if ev.get("cancelled", False):
            continue
        ev_start = to_utc(ev["start"])
        ev_end = to_utc(ev["end"])
        if ev_start <= current_utc <= ev_end:
            if should_include_event(ev, user_groups):
                return normalize_doc_dates(dict(ev))

    return None


async def get_next_para(user_id: int, current_dt: Optional[datetime] = None) -> Optional[Dict[str, Any]]:
    if current_dt is None:
        current_dt = datetime.now(OFFSET)
    current_utc = to_utc(current_dt)

    user = await get_user(user_id)
    user_groups = user.get("groups", {}) if user else {}

    doc = await schedules_col.find_one({"_id": user_id})
    if not doc or "events" not in doc:
        return None

    for ev in doc["events"]:
        if ev.get("cancelled", False):
            continue
        ev_start = to_utc(ev["start"])
        if ev_start > current_utc:
            if should_include_event(ev, user_groups):
                return normalize_doc_dates(dict(ev))

    return None


async def get_day_schedule(user_id: int, target_date: datetime.date) -> List[Dict[str, Any]]:
    start_of_day = to_utc(datetime.combine(target_date, time.min).replace(tzinfo=OFFSET))
    end_of_day = to_utc(datetime.combine(target_date, time.max).replace(tzinfo=OFFSET))

    user = await get_user(user_id)
    user_groups = user.get("groups", {}) if user else {}

    doc = await schedules_col.find_one({"_id": user_id})
    if not doc or "events" not in doc:
        return []

    result = [
        normalize_doc_dates(dict(ev))
        for ev in doc["events"]
        if start_of_day <= to_utc(ev["start"]) <= end_of_day and should_include_event(ev, user_groups)
    ]
    result.sort(key=lambda x: x["start"])
    return result


async def get_week_schedule(user_id: int, start_of_week: datetime, end_of_week: datetime) -> List[Dict[str, Any]]:
    start_utc = to_utc(start_of_week)
    end_utc = to_utc(end_of_week)

    user = await get_user(user_id)
    user_groups = user.get("groups", {}) if user else {}

    doc = await schedules_col.find_one({"_id": user_id})
    if not doc or "events" not in doc:
        return []

    result = [
        normalize_doc_dates(dict(ev))
        for ev in doc["events"]
        if start_utc <= to_utc(ev["start"]) <= end_utc and should_include_event(ev, user_groups)
    ]
    result.sort(key=lambda x: x["start"])
    return result


async def get_user_courses_meta(user_id: int) -> Dict[str, Dict[str, Any]]:
    """Returns a dict of all courses with their names, codes, and available groups."""
    doc = await schedules_col.find_one({"_id": user_id})
    user = await get_user(user_id)
    user_courses = user.get("courses", {}) if user else {}

    courses_meta: Dict[str, Dict[str, Any]] = {}

    if doc and "events" in doc:
        for ev in doc["events"]:
            cid = ev.get("id_cours")
            if not cid:
                continue

            if cid not in courses_meta:
                title = ev.get("title") or user_courses.get(cid, {}).get("name") or cid
                code = user_courses.get(cid, {}).get("code")
                courses_meta[cid] = {
                    "id": cid,
                    "name": title,
                    "code": code,
                    "groups": set(),
                }

            if ev.get("group"):
                courses_meta[cid]["groups"].add(ev["group"])

    for cid, data in courses_meta.items():
        data["groups"] = sorted(list(data["groups"]))

    return courses_meta
