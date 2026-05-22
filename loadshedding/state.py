"""A tiny persistent marker so ``check`` warns once per slot, not every tick.

Lives in XDG_STATE_HOME (regenerable-but-worth-keeping runtime state), separate
from the user's config and from the regenerable schedule cache.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

APP = "loadshedding"


def state_dir() -> Path:
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    return Path(base) / APP


def _path() -> Path:
    return state_dir() / "last-warned.json"


def read_last_warned() -> str | None:
    """ISO start of the slot we last warned about, or None."""
    try:
        return json.loads(_path().read_text()).get("slot_start")
    except (OSError, ValueError, json.JSONDecodeError):
        return None


def write_last_warned(slot_start: str) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"slot_start": slot_start}))
    tmp.replace(path)
