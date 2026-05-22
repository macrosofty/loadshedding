"""A thin client for the EskomSePush Business API 2.0.

Docs:  https://documentation.sepush.co.za/  (key from eskomsepush.gumroad.com/l/api)
Base:  https://developer.sepush.co.za/business/2.0
Auth:  a ``Token: <key>`` header.

The free tier allows roughly 50 calls/day, so callers must cache — fetch the
schedule once and work off it, don't poll per tick. We keep this client
deliberately dumb: it makes one request and hands back parsed JSON. Caching,
scheduling, and "what to tell the user" live elsewhere.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Callable

BASE_URL = "https://developer.sepush.co.za/business/2.0"
USER_AGENT = "loadshedding-aware (+https://github.com/macrosofty/loadshedding)"
DEFAULT_TIMEOUT = 15.0

# An opener takes (Request, timeout) and returns something with .read().
# Injectable so tests don't touch the network.
Opener = Callable[[urllib.request.Request, float], Any]


class SePushError(Exception):
    """Any failure talking to EskomSePush."""


class AuthError(SePushError):
    """Token missing, invalid, or rejected (HTTP 403)."""


class QuotaError(SePushError):
    """Daily request quota exhausted (HTTP 429)."""


class SePushClient:
    def __init__(
        self,
        token: str,
        *,
        base_url: str = BASE_URL,
        timeout: float = DEFAULT_TIMEOUT,
        opener: Opener | None = None,
    ) -> None:
        if not token:
            raise AuthError("no API token set — run `loadshedding setup` first.")
        self._token = token
        self._base = base_url.rstrip("/")
        self._timeout = timeout
        self._opener = opener or self._default_opener

    @staticmethod
    def _default_opener(req: urllib.request.Request, timeout: float) -> Any:
        return urllib.request.urlopen(req, timeout=timeout)

    def _get(self, path: str, params: dict[str, str] | None = None) -> dict:
        url = f"{self._base}/{path.lstrip('/')}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(
            url,
            headers={"Token": self._token, "User-Agent": USER_AGENT},
        )
        try:
            resp = self._opener(req, self._timeout)
            body = resp.read()
        except urllib.error.HTTPError as exc:
            self._raise_for_status(exc)  # always raises
        except urllib.error.URLError as exc:
            raise SePushError(f"could not reach EskomSePush: {exc.reason}") from exc
        try:
            return json.loads(body)
        except (json.JSONDecodeError, ValueError) as exc:
            raise SePushError("EskomSePush returned a response we couldn't read") from exc

    @staticmethod
    def _raise_for_status(exc: urllib.error.HTTPError) -> None:
        code = exc.code
        if code == 403:
            raise AuthError(
                "EskomSePush rejected the token (403). Re-check it with `loadshedding setup`."
            ) from exc
        if code == 429:
            raise QuotaError(
                "EskomSePush daily quota reached (429). It resets tomorrow."
            ) from exc
        if code == 404:
            raise SePushError("EskomSePush: not found (404) — is the area id right?") from exc
        raise SePushError(f"EskomSePush returned HTTP {code}") from exc

    # ── Endpoints ─────────────────────────────────────────────────────────
    def area(self, area_id: str, *, test: str | None = None) -> dict:
        """Schedule + live events for one area. ``test`` forces a stage for trials."""
        params = {"id": area_id}
        if test:
            params["test"] = test
        return self._get("area", params)

    def areas_search(self, text: str) -> list[dict]:
        """Find an area id by name. Returns ``[{id, name, region}, ...]``."""
        return self._get("areas_search", {"text": text}).get("areas", [])

    def areas_nearby(self, lat: float, lon: float) -> list[dict]:
        """Find areas by GPS. Same shape as :meth:`areas_search`."""
        return self._get("areas_nearby", {"lat": str(lat), "lon": str(lon)}).get("areas", [])

    def status(self) -> dict:
        """National + municipal current stage and upcoming changes."""
        return self._get("status").get("status", {})

    def allowance(self) -> dict:
        """Today's quota: ``{count, limit, type}``. Free, doesn't itself count."""
        return self._get("allowance").get("allowance", {})
