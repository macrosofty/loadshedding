"""User-facing strings — shared by the CLI and the notifier.

Voice: dry and friendly. We report and we warn; we don't nag, and we never
claim more lead time than there is.
"""
from __future__ import annotations

from datetime import datetime

from loadshedding.schedule import Outlook, Slot


def describe_stage(slot: Slot | None) -> str:
    if slot is None or slot.stage is None:
        return "Load-shedding"
    return f"Stage {slot.stage}"


def fmt_duration(minutes: int) -> str:
    if minutes < 60:
        return f"{minutes}m"
    hours, mins = divmod(minutes, 60)
    return f"{hours}h{mins:02d}m" if mins else f"{hours}h"


def fmt_clock(when: datetime, now: datetime) -> str:
    # `when` keeps its own SAST offset from the API; format in that local time.
    local_now = now.astimezone(when.tzinfo)
    if when.date() == local_now.date():
        return when.strftime("%H:%M")
    return when.strftime("%a %H:%M")


def human_status(view: Outlook) -> str:
    if view.state == "clear":
        return f"{view.area_name}: nothing on the schedule — power's all yours."
    if view.state == "on":
        end = fmt_clock(view.active.end, view.now)
        left = fmt_duration(view.minutes_until_end or 0)
        return (
            f"{view.area_name}: {describe_stage(view.active)} on now — "
            f"back at {end} ({left} left)."
        )
    start = fmt_clock(view.upcoming.start, view.now)
    until = fmt_duration(view.minutes_until_start or 0)
    return f"{view.area_name}: {describe_stage(view.upcoming)} at {start} — in {until}."


def json_status(view: Outlook) -> dict:
    current = view.active or view.upcoming
    return {
        "area": view.area_name,
        "state": view.state,
        "stage": current.stage if current else None,
        "start": view.upcoming.start.isoformat() if view.upcoming else None,
        "active_until": view.active.end.isoformat() if view.active else None,
        "minutes_until_start": view.minutes_until_start,
        "minutes_until_end": view.minutes_until_end,
        "checked_at": view.now.isoformat(),
    }


def warning_text(slot: Slot, view: Outlook) -> tuple[str, str]:
    """Summary + body for the early-warning notification."""
    until = fmt_duration(view.minutes_until_start or 0)
    start = fmt_clock(slot.start, view.now)
    summary = f"Loadshed in {until} — {describe_stage(slot)}"
    body = f"{view.area_name}: starts {start}. Save your work."
    return summary, body
