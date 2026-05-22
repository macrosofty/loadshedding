"""Load-Shedding Aware — know when the grid blinks, get warned early.

A small, local-first warner for South African load shedding. It asks the
EskomSePush API when your area is next scheduled to go dark and tells you
before it happens. Opt-in, no telemetry, no accounts.
"""
from __future__ import annotations

from pathlib import Path


def _read_version() -> str:
    # VERSION sits at the repo/AppDir root next to the package. release.sh
    # bumps it; the AppImage build copies it alongside. Fall back gracefully
    # when neither is present (e.g. an odd install layout).
    try:
        return (Path(__file__).resolve().parent.parent / "VERSION").read_text().strip()
    except OSError:
        return "0.0.0"


__version__ = _read_version()
