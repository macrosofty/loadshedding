"""The schedule cache must respect TTL (to spare the quota) and degrade to a
stale copy when EskomSePush can't be reached."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from loadshedding import cache
from loadshedding.sepush import SePushError

FIXTURES = Path(__file__).parent / "fixtures"


class FakeClient:
    """Counts calls and can be told to fail."""

    def __init__(self, payload: dict, fail: bool = False):
        self.payload = payload
        self.fail = fail
        self.calls = 0

    def area(self, area_id: str, **kwargs) -> dict:
        self.calls += 1
        if self.fail:
            raise SePushError("boom")
        return self.payload


@pytest.fixture
def area_payload() -> dict:
    return json.loads((FIXTURES / "area_milnerton.json").read_text())


@pytest.fixture(autouse=True)
def _isolate_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path))


def test_first_call_fetches_and_writes(area_payload):
    client = FakeClient(area_payload)
    now = datetime(2026, 5, 22, 12, 0, tzinfo=timezone.utc)
    result = cache.get_area(client, "capetown-8-milnerton", ttl_minutes=60, now=now)
    assert client.calls == 1
    assert result.from_cache is False
    assert result.stale is False
    assert cache._area_path("capetown-8-milnerton").exists()


def test_within_ttl_serves_cache_without_fetching(area_payload):
    client = FakeClient(area_payload)
    t0 = datetime(2026, 5, 22, 12, 0, tzinfo=timezone.utc)
    cache.get_area(client, "a", ttl_minutes=60, now=t0)
    result = cache.get_area(client, "a", ttl_minutes=60, now=t0 + timedelta(minutes=30))
    assert client.calls == 1  # no second fetch
    assert result.from_cache is True
    assert result.stale is False


def test_past_ttl_refetches(area_payload):
    client = FakeClient(area_payload)
    t0 = datetime(2026, 5, 22, 12, 0, tzinfo=timezone.utc)
    cache.get_area(client, "a", ttl_minutes=60, now=t0)
    cache.get_area(client, "a", ttl_minutes=60, now=t0 + timedelta(minutes=61))
    assert client.calls == 2


def test_force_bypasses_ttl(area_payload):
    client = FakeClient(area_payload)
    t0 = datetime(2026, 5, 22, 12, 0, tzinfo=timezone.utc)
    cache.get_area(client, "a", ttl_minutes=60, now=t0)
    cache.get_area(client, "a", ttl_minutes=60, now=t0, force=True)
    assert client.calls == 2


def test_failed_refetch_falls_back_to_stale(area_payload):
    # Seed the cache, then make the client fail and let the TTL lapse.
    seed = FakeClient(area_payload)
    t0 = datetime(2026, 5, 22, 12, 0, tzinfo=timezone.utc)
    cache.get_area(seed, "a", ttl_minutes=60, now=t0)

    broken = FakeClient(area_payload, fail=True)
    result = cache.get_area(broken, "a", ttl_minutes=60, now=t0 + timedelta(hours=3))
    assert result.from_cache is True
    assert result.stale is True
    assert result.payload["info"]["name"] == "Milnerton (8)"


def test_failure_with_no_cache_raises():
    broken = FakeClient({}, fail=True)
    with pytest.raises(SePushError):
        cache.get_area(broken, "never-fetched", ttl_minutes=60)
