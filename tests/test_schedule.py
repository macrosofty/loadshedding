"""Schedule logic — the bit everything else trusts. Tested against a recorded
/area fixture with an explicit `now`, so it's deterministic and needs no key."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from loadshedding.schedule import Slot, outlook, parse_events

FIXTURES = Path(__file__).parent / "fixtures"


def _area() -> dict:
    return json.loads((FIXTURES / "area_milnerton.json").read_text())


def _sast(text: str) -> datetime:
    return datetime.fromisoformat(text)


def test_upcoming_slot_before_it_starts():
    view = outlook(_area(), now=_sast("2026-05-22T17:00:00+02:00"))
    assert view.state == "scheduled"
    assert view.active is None
    assert view.upcoming.stage == 2
    assert view.minutes_until_start == 180  # 17:00 → 20:00
    assert view.minutes_until_end is None


def test_active_slot_in_progress():
    view = outlook(_area(), now=_sast("2026-05-22T21:00:00+02:00"))
    assert view.state == "on"
    assert view.active.stage == 2
    assert view.minutes_until_end == 90  # 21:00 → 22:30
    # The next morning's slot is still the upcoming one.
    assert view.upcoming.start == _sast("2026-05-23T04:00:00+02:00")


def test_clear_once_everything_is_past():
    view = outlook(_area(), now=_sast("2026-05-23T07:00:00+02:00"))
    assert view.state == "clear"
    assert view.active is None
    assert view.upcoming is None
    assert view.minutes_until_start is None


def test_now_in_a_different_timezone_still_lines_up():
    # 15:00 UTC == 17:00 SAST → same 3-hour countdown to the 20:00 slot.
    view = outlook(_area(), now=datetime(2026, 5, 22, 15, 0, tzinfo=timezone.utc))
    assert view.minutes_until_start == 180


def test_stage_parsing():
    assert Slot(_sast("2026-05-22T20:00:00+02:00"), _sast("2026-05-22T22:30:00+02:00"), "Stage 4").stage == 4
    assert Slot(_sast("2026-05-22T20:00:00+02:00"), _sast("2026-05-22T22:30:00+02:00"), "Loadshedding").stage is None


def test_parse_events_skips_malformed_and_sorts():
    events = [
        {"start": "2026-05-22T20:00:00+02:00", "end": "2026-05-22T22:30:00+02:00", "note": "Stage 2"},
        {"start": "not-a-date", "end": "2026-05-22T22:30:00+02:00", "note": "Stage 9"},
        {"note": "missing times"},
        {"start": "2026-05-22T04:00:00+02:00", "end": "2026-05-22T06:30:00+02:00", "note": "Stage 1"},
    ]
    slots = parse_events(events)
    assert [s.stage for s in slots] == [1, 2]  # malformed dropped, sorted by start


def test_minutes_round_up_never_overstates_lead():
    # 90s before the slot rounds up to 2 min, not down to 1.
    view = outlook(_area(), now=_sast("2026-05-22T19:58:30+02:00"))
    assert view.minutes_until_start == 2
