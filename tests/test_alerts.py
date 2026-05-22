"""Warn-once-per-slot policy and the warning text."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from loadshedding.schedule import due_warning, outlook
from loadshedding.text import warning_text

FIXTURES = Path(__file__).parent / "fixtures"


def _area() -> dict:
    return json.loads((FIXTURES / "area_milnerton.json").read_text())


def _sast(text: str) -> datetime:
    return datetime.fromisoformat(text)


def test_no_warning_when_slot_is_far_off():
    view = outlook(_area(), now=_sast("2026-05-22T17:00:00+02:00"))  # 3h out
    assert due_warning(view, lead_minutes=15, already_warned_start=None) is None


def test_warns_inside_lead_window():
    view = outlook(_area(), now=_sast("2026-05-22T19:50:00+02:00"))  # 10 min out
    slot = due_warning(view, lead_minutes=15, already_warned_start=None)
    assert slot is not None
    assert slot.stage == 2


def test_does_not_repeat_for_same_slot():
    view = outlook(_area(), now=_sast("2026-05-22T19:50:00+02:00"))
    already = view.upcoming.start.isoformat()
    assert due_warning(view, lead_minutes=15, already_warned_start=already) is None


def test_no_warning_while_active():
    view = outlook(_area(), now=_sast("2026-05-22T21:00:00+02:00"))  # mid-slot
    assert due_warning(view, lead_minutes=15, already_warned_start=None) is None


def test_no_warning_when_clear():
    view = outlook(_area(), now=_sast("2026-05-23T07:00:00+02:00"))
    assert due_warning(view, lead_minutes=15, already_warned_start=None) is None


def test_warning_text_reads_right():
    view = outlook(_area(), now=_sast("2026-05-22T19:45:00+02:00"))  # 15 min out
    summary, body = warning_text(view.upcoming, view)
    assert summary == "Loadshed in 15m — Stage 2"
    assert body == "Milnerton (8): starts 20:00. Save your work."
