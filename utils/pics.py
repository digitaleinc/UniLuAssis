from pathlib import Path
from typing import Optional
from config import PICS_DIR


def get_room_picture_path(room: Optional[str]) -> Optional[Path]:
    """
    Checks if a picture exists in PICS_DIR for the given room name.
    Handles multiple rooms separated by ';' by checking the first room.
    Example: '4.500' -> PICS_DIR / '4.500.png'
    """
    if not room or not PICS_DIR.exists():
        return None

    # Handle rooms with delimiters like "4.520 ; 1.601" or "3.530 ; 3.350"
    candidates = [r.strip() for r in room.replace(";", ",").split(",") if r.strip()]

    for candidate in candidates:
        pic_path = PICS_DIR / f"{candidate}.png"
        if pic_path.is_file():
            return pic_path

    return None
