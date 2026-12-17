import re
from datetime import datetime
from typing import Any, Dict, List
from icalendar import Calendar
from config import OFFSET, BUILDING_ABBR


def extract_title_and_group(summary: str) -> tuple[str, str | None]:
    """
    Extracts base title and optional group from summary.
    e.g. 'Linear Algebra 1 - TD - Group 2' -> ('Linear Algebra 1', 'Group 2')
    e.g. 'Web Development - CM' -> ('Web Development', None)
    """
    raw = summary.strip()
    group = None
    m_grp = re.search(r"Group\s+(\d+|[A-Za-z]+)", raw, re.IGNORECASE)
    if m_grp:
        group = f"Group {m_grp.group(1)}"

    # Strip - CM, - TD, - TP suffixes and anything following
    clean_title = re.sub(r"\s*-\s*(?:CM|TD|TP|EV|CC|CI)\b.*$", "", raw, flags=re.IGNORECASE).strip()
    if not clean_title:
        clean_title = raw

    return clean_title, group


def parse_schedule_ics(ics_content: str | bytes) -> List[Dict[str, Any]]:
    """
    Parses an ICS calendar file into the normalized schedule document structure.
    Extracts course name and group from SUMMARY.
    """
    cal = Calendar.from_ical(ics_content)
    normalized: List[Dict[str, Any]] = []

    for component in cal.walk():
        if component.name != "VEVENT":
            continue

        uid = str(component.get("UID", ""))
        id_val = uid
        course_id = None
        if "_" in uid:
            parts = uid.split("_", 1)
            id_val = parts[0]
            course_id = parts[1]

        # Datetimes
        dtstart = component.get("DTSTART").dt
        dtend = component.get("DTEND").dt
        if isinstance(dtstart, datetime):
            if dtstart.tzinfo is None:
                dtstart = dtstart.replace(tzinfo=OFFSET)
        else:
            dtstart = datetime.combine(dtstart, datetime.min.time()).replace(tzinfo=OFFSET)

        if isinstance(dtend, datetime):
            if dtend.tzinfo is None:
                dtend = dtend.replace(tzinfo=OFFSET)
        else:
            dtend = datetime.combine(dtend, datetime.min.time()).replace(tzinfo=OFFSET)

        summary = str(component.get("SUMMARY", "")).strip()
        description = str(component.get("DESCRIPTION", "")).strip()
        location = str(component.get("LOCATION", "")).strip()
        status = str(component.get("STATUS", "")).strip()

        categories_prop = component.get("CATEGORIES")
        if categories_prop is not None:
            if hasattr(categories_prop, "to_ical"):
                categories = categories_prop.to_ical().decode("utf-8").strip()
            else:
                categories = str(categories_prop).strip()
        else:
            categories = ""

        # Parse Room & Building from description / location
        room = None
        building = None
        desc_clean = description.replace(r"\;", ";").replace(r"\,", ",")
        m = re.search(r"Room\s+([^@]+)\s+@\s+(.+)", desc_clean, re.IGNORECASE)
        if m:
            room = m.group(1).strip()
            building = m.group(2).strip()
        else:
            loc_clean = location.replace(r"\,", ",").replace(r"\;", ";")
            if "," in loc_clean:
                building = loc_clean.split(",")[0].strip()
            room = desc_clean or loc_clean

        is_event = (categories == "EV") or (course_id is None)
        entry_kind = "event" if is_event else "seance"

        title, group = extract_title_and_group(summary)
        course_type = categories or ("EV" if is_event else "CM")
        b_abbr = BUILDING_ABBR.get(building, building or "")

        doc = {
            "entry_kind": entry_kind,
            "id": id_val,
            "seance_type": "EV" if is_event else "CO",
            "id_cours": course_id,
            "title": title,
            "group": group,
            "type": course_type,
            "room": room,
            "building": building,
            "building_abbreviation": b_abbr,
            "cancelled": (status.upper() == "CANCELLED"),
            "start": dtstart,
            "end": dtend,
        }
        normalized.append(doc)

    return normalized
