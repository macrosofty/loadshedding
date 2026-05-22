"""Config round-trips, and the token file is private from the first byte."""
from __future__ import annotations

import stat

from loadshedding import config


def test_roundtrip(tmp_path):
    path = tmp_path / "config.toml"
    cfg = config.Config(token="abc-123", area_id="capetown-8-milnerton", area_name="Milnerton (8)", lead_minutes=30)
    config.save(cfg, path)
    loaded = config.load(path)
    assert loaded == cfg


def test_missing_file_is_empty_not_an_error(tmp_path):
    cfg = config.load(tmp_path / "nope.toml")
    assert cfg == config.Config()
    assert not cfg.is_complete


def test_is_complete_needs_token_and_area():
    assert not config.Config(token="x").is_complete
    assert not config.Config(area_id="y").is_complete
    assert config.Config(token="x", area_id="y").is_complete


def test_saved_file_is_0600(tmp_path):
    path = tmp_path / "config.toml"
    config.save(config.Config(token="secret"), path)
    mode = stat.S_IMODE(path.stat().st_mode)
    assert mode == 0o600


def test_token_with_quotes_survives(tmp_path):
    path = tmp_path / "config.toml"
    tricky = 'has"quote\\and-backslash'
    config.save(config.Config(token=tricky, area_id="a"), path)
    assert config.load(path).token == tricky
