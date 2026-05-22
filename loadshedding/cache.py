"""Quota-aware cache of the area schedule.

The EskomSePush free tier allows ~50 calls/day, so we fetch the schedule at
most once per TTL and let many ticks read the cached copy. If a refetch fails
but we have an older copy, we keep using it (flagged stale) rather than going
dark — an honest degrade beats a crash.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from loadshedding.sepush import SePushClient, SePushError

APP = "loadshedding"


def cache_dir() -> Path:
    base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
    return Path(base) / APP


def _area_path(area_id: str) -> Path:
    safe = area_id.replace("/", "_")
    return cache_dir() / f"area-{safe}.json"


@dataclass
class CachedArea:
    payload: dict
    fetched_at: datetime
    from_cache: bool  # served from disk without a fresh fetch this call
    stale: bool  # older than TTL, but a refetch failed so we kept it


def _read(path: Path) -> tuple[dict, datetime] | None:
    try:
        raw = json.loads(path.read_text())
        return raw["payload"], datetime.fromisoformat(raw["fetched_at"])
    except (OSError, KeyError, ValueError, json.JSONDecodeError):
        return None


def _write(path: Path, payload: dict, fetched_at: datetime) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({"payload": payload, "fetched_at": fetched_at.isoformat()}))
    tmp.replace(path)  # atomic — never leave a half-written cache


def get_area(
    client: SePushClient,
    area_id: str,
    *,
    ttl_minutes: int,
    now: datetime | None = None,
    force: bool = False,
) -> CachedArea:
    """Return the area schedule, refetching only when the cache is stale."""
    now = now or datetime.now(timezone.utc)
    path = _area_path(area_id)
    cached = _read(path)

    fresh_enough = (
        cached is not None
        and not force
        and (now - cached[1]).total_seconds() < ttl_minutes * 60
    )
    if fresh_enough:
        return CachedArea(cached[0], cached[1], from_cache=True, stale=False)

    try:
        payload = client.area(area_id)
    except SePushError:
        if cached is not None:
            # Keep the old schedule rather than failing the whole tick.
            return CachedArea(cached[0], cached[1], from_cache=True, stale=True)
        raise
    _write(path, payload, now)
    return CachedArea(payload, now, from_cache=False, stale=False)
