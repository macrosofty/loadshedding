"""User settings: the EskomSePush API key and the chosen area.

Stored at ``~/.config/loadshedding/config.toml`` (XDG-respecting), mode 0600.
The token is the user's own — supplied at ``loadshedding setup``. It never
ships in the repo and we never log it.
"""
from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

APP = "loadshedding"

# Default minutes of warning before a slot. Tunable later (Tier 2).
DEFAULT_LEAD_MINUTES = 15

# How long a cached schedule is trusted before a refetch. The free API tier
# is ~50 calls/day, so an hour keeps us well under quota even running all day.
DEFAULT_CACHE_TTL_MINUTES = 60


def config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return Path(base) / APP


def config_path() -> Path:
    return config_dir() / "config.toml"


@dataclass
class Config:
    token: str = ""
    area_id: str = ""
    area_name: str = ""
    lead_minutes: int = DEFAULT_LEAD_MINUTES
    cache_ttl_minutes: int = DEFAULT_CACHE_TTL_MINUTES

    @property
    def is_complete(self) -> bool:
        """Enough set to actually do anything (a token and an area)."""
        return bool(self.token and self.area_id)


def load(path: Path | None = None) -> Config:
    """Read config; a missing file is an empty (incomplete) Config, not an error."""
    path = path or config_path()
    if not path.exists():
        return Config()
    with path.open("rb") as fh:
        data = tomllib.load(fh)
    return Config(
        token=str(data.get("token", "")),
        area_id=str(data.get("area_id", "")),
        area_name=str(data.get("area_name", "")),
        lead_minutes=int(data.get("lead_minutes", DEFAULT_LEAD_MINUTES)),
        cache_ttl_minutes=int(data.get("cache_ttl_minutes", DEFAULT_CACHE_TTL_MINUTES)),
    )


def save(cfg: Config, path: Path | None = None) -> Path:
    """Write config 0600 from the first byte — never briefly world-readable."""
    path = path or config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # O_CREAT with mode 0o600 so the token is private the instant it lands.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        fh.write(_to_toml(cfg))
    # If the file pre-existed with looser perms, tighten it.
    os.chmod(path, 0o600)
    return path


def _toml_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"')


def _to_toml(cfg: Config) -> str:
    return "\n".join(
        [
            "# Load-Shedding Aware — your settings.",
            "# This token is yours. Keep it private; don't share or commit it.",
            f'token = "{_toml_escape(cfg.token)}"',
            f'area_id = "{_toml_escape(cfg.area_id)}"',
            f'area_name = "{_toml_escape(cfg.area_name)}"',
            f"lead_minutes = {int(cfg.lead_minutes)}",
            f"cache_ttl_minutes = {int(cfg.cache_ttl_minutes)}",
            "",
        ]
    )
