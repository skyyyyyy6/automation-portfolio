import json
import os
from datetime import datetime, timedelta
from typing import List, Optional

import pytz

from config import TIMEZONE, WEEKDAY_SLOTS, WEEKEND_SLOTS, STATE_FILE

TZ = pytz.timezone(TIMEZONE)


def now_wib() -> datetime:
    return datetime.now(TZ)


def slot_datetime(date: datetime, slot_str: str) -> datetime:
    h, m = map(int, slot_str.split(":"))
    dt = date.replace(hour=h, minute=m, second=0, microsecond=0)
    if dt.tzinfo is None:
        dt = TZ.localize(dt)
    return dt


def slots_for_date(date: datetime) -> List[datetime]:
    slot_strings = WEEKDAY_SLOTS if date.weekday() < 5 else WEEKEND_SLOTS
    slots = []
    for s in slot_strings:
        dt = slot_datetime(date, s)
        if s == "00:00":
            dt = slot_datetime(date + timedelta(days=1), s)
        slots.append(dt)
    return slots


def next_slot(from_time: Optional[datetime] = None) -> datetime:
    now = from_time or now_wib()

    for slot in slots_for_date(now):
        if slot > now:
            return slot

    tomorrow = now + timedelta(days=1)
    for slot in slots_for_date(tomorrow):
        if slot > now:
            return slot

    return now + timedelta(hours=4)


def load_state() -> dict:
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return json.load(f)
    return {}


def save_state(state: dict):
    with open(STATE_FILE, "w") as f:
        json.dump(state, f, indent=2, default=str)


def update_state_after_run(state: dict, content_list: list, rotation: dict) -> dict:
    now  = now_wib()
    slot = next_slot(now)

    state["last_run"]         = now.isoformat()
    state["next_slot"]        = slot.isoformat()
    state["format_rotation"]  = rotation

    today_str = now.strftime("%Y-%m-%d")
    if state.get("posts_date") != today_str:
        state["posts_date"]  = today_str
        state["posts_today"] = 0
    state["posts_today"] = state.get("posts_today", 0) + 1

    return state


