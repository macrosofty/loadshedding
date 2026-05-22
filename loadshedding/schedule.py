"""Turn an EskomSePush ``/area`` response into "what do I tell the user now".

The ``/area`` payload already gives a computed ``events`` list: concrete
start/end datetimes with a ``note`` like "Stage 2". That's the authoritative
"what's actually scheduled" feed — it folds the live national stage into the
area's timetable — so we read it directly rather than reconstructing slots
from the raw stage grid.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone

_STAGE_RE = re.compile(r"stage\s*(\d+)", re.IGNORECASE)


@dataclass(frozen=True)
class Slot:
    """One scheduled load-shedding window."""

    start: datetime
    end: datetime
    note: str = ""

    @property
    def stage(self) -> int | None:
        match = _STAGE_RE.search(self.note or "")
        return int(match.group(1)) if match else None

    def is_active(self, now: datetime) -> bool:
        return self.start <= now < self.end


def parse_events(events: list[dict] | None) -> list[Slot]:
    """Parse the ``events`` array into sorted :class:`Slot`s, skipping junk."""
    slots: list[Slot] = []
    for event in events or []:
        start, end = event.get("start"), event.get("end")
        if not start or not end:
            continue
        try:
            slot = Slot(
                start=datetime.fromisoformat(start),
                end=datetime.fromisoformat(end),
                note=event.get("note", ""),
            )
        except (ValueError, TypeError):
            continue
        slots.append(slot)
    slots.sort(key=lambda s: s.start)
    return slots


@dataclass(frozen=True)
class Outlook:
    """The one thing the user cares about: what's happening, and when's next."""

    area_name: str
    now: datetime
    active: Slot | None  # a slot in progress right now, if any
    upcoming: Slot | None  # the next slot that hasn't started yet

    @property
    def state(self) -> str:
        if self.active:
            return "on"  # load-shedding happening now
        if self.upcoming:
            return "scheduled"
        return "clear"

    @property
    def minutes_until_start(self) -> int | None:
        if not self.upcoming:
            return None
        return _minutes_between(self.now, self.upcoming.start)

    @property
    def minutes_until_end(self) -> int | None:
        if not self.active:
            return None
        return _minutes_between(self.now, self.active.end)


def outlook(area_payload: dict, now: datetime | None = None) -> Outlook:
    """Reduce an ``/area`` payload to an :class:`Outlook` as of ``now`` (UTC default)."""
    now = now or datetime.now(timezone.utc)
    slots = parse_events(area_payload.get("events", []))
    name = (area_payload.get("info") or {}).get("name") or "your area"
    active = next((s for s in slots if s.is_active(now)), None)
    upcoming = next((s for s in slots if s.start > now), None)
    return Outlook(area_name=name, now=now, active=active, upcoming=upcoming)


def due_warning(
    view: Outlook,
    *,
    lead_minutes: int,
    already_warned_start: str | None,
) -> Slot | None:
    """The slot to warn about right now, or ``None``.

    Warn once per slot, when it's scheduled to start within ``lead_minutes``
    and we haven't already warned for that exact slot (``already_warned_start``
    is the ISO start we last warned about).
    """
    if view.state != "scheduled" or view.upcoming is None:
        return None
    minutes = view.minutes_until_start
    if minutes is None or minutes > lead_minutes:
        return None
    if already_warned_start == view.upcoming.start.isoformat():
        return None
    return view.upcoming


def _minutes_between(a: datetime, b: datetime) -> int:
    """Whole minutes from ``a`` to ``b``, rounded up, floored at 0.

    Rounding up means "in 0 min" only shows once we're truly at/after the mark,
    so a warning never claims more lead time than there is.
    """
    seconds = (b - a).total_seconds()
    return max(0, -(-int(seconds) // 60) if seconds >= 0 else 0)
