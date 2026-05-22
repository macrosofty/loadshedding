"""Unit-file generation. We don't drive real systemctl in tests."""
from __future__ import annotations

from loadshedding import service


def test_install_units_writes_both_files(tmp_path):
    unit_dir = service.install_units(tmp_path, command="/usr/bin/loadshedding check")
    svc = (unit_dir / service.SERVICE_NAME).read_text()
    timer = (unit_dir / service.TIMER_NAME).read_text()
    assert "ExecStart=/usr/bin/loadshedding check" in svc
    assert "Type=oneshot" in svc
    assert "OnUnitActiveSec=5min" in timer
    assert "WantedBy=timers.target" in timer


def test_check_command_uses_launcher_when_on_path(monkeypatch):
    monkeypatch.setattr(service.shutil, "which", lambda _: "/usr/bin/loadshedding")
    assert service.check_command() == "/usr/bin/loadshedding check"


def test_check_command_falls_back_to_module(monkeypatch):
    monkeypatch.setattr(service.shutil, "which", lambda _: None)
    cmd = service.check_command()
    assert cmd.endswith("-m loadshedding check")
