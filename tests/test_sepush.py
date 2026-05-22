"""Client builds the right request and maps HTTP errors to our exceptions.
A fake opener stands in for the network — no key, no calls out."""
from __future__ import annotations

import io
import json
import urllib.error
from pathlib import Path

import pytest

from loadshedding.sepush import AuthError, QuotaError, SePushClient, SePushError

FIXTURES = Path(__file__).parent / "fixtures"


class FakeOpener:
    """Records the last Request; returns canned bytes or raises."""

    def __init__(self, body: bytes = b"{}", error: Exception | None = None):
        self.body = body
        self.error = error
        self.last_request = None

    def __call__(self, req, timeout):
        self.last_request = req
        if self.error:
            raise self.error
        return io.BytesIO(self.body)


def _http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("http://x", code, "nope", {}, io.BytesIO(b""))


def test_empty_token_refused():
    with pytest.raises(AuthError):
        SePushClient("")


def test_area_sets_token_header_and_url():
    opener = FakeOpener(body=(FIXTURES / "area_milnerton.json").read_bytes())
    client = SePushClient("tok-abc", opener=opener)
    payload = client.area("capetown-8-milnerton")
    assert payload["info"]["name"] == "Milnerton (8)"
    req = opener.last_request
    assert req.get_header("Token") == "tok-abc"
    assert req.full_url == (
        "https://developer.sepush.co.za/business/2.0/area?id=capetown-8-milnerton"
    )


def test_areas_search_returns_list():
    opener = FakeOpener(body=(FIXTURES / "areas_search.json").read_bytes())
    client = SePushClient("tok", opener=opener)
    results = client.areas_search("milnerton")
    assert [a["id"] for a in results] == ["capetown-8-milnerton", "capetown-15-parklands"]
    assert "areas_search?text=milnerton" in opener.last_request.full_url


def test_allowance_unwraps_envelope():
    opener = FakeOpener(body=(FIXTURES / "allowance.json").read_bytes())
    client = SePushClient("tok", opener=opener)
    assert client.allowance() == {"count": 12, "limit": 50, "type": "daily"}


def test_403_becomes_autherror():
    client = SePushClient("tok", opener=FakeOpener(error=_http_error(403)))
    with pytest.raises(AuthError):
        client.area("x")


def test_429_becomes_quotaerror():
    client = SePushClient("tok", opener=FakeOpener(error=_http_error(429)))
    with pytest.raises(QuotaError):
        client.status()


def test_unreachable_host_becomes_sepusherror():
    client = SePushClient("tok", opener=FakeOpener(error=urllib.error.URLError("down")))
    with pytest.raises(SePushError):
        client.allowance()


def test_garbage_body_becomes_sepusherror():
    client = SePushClient("tok", opener=FakeOpener(body=b"not json"))
    with pytest.raises(SePushError):
        client.area("x")
