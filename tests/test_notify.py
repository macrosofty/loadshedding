"""Notification dispatch: prefer notify-send, fall back to gdbus, honest no-op."""
from __future__ import annotations

from loadshedding import notify


def test_noop_when_no_backend(monkeypatch):
    monkeypatch.setattr(notify.shutil, "which", lambda _: None)
    assert notify.notify("hi", "there") is False


def test_prefers_notify_send(monkeypatch):
    calls = []
    monkeypatch.setattr(notify.shutil, "which", lambda exe: f"/usr/bin/{exe}")
    monkeypatch.setattr(notify, "_run", lambda cmd: calls.append(cmd) or True)
    assert notify.notify("Loadshed soon", "body", urgency="critical") is True
    assert len(calls) == 1  # short-circuits before gdbus
    assert calls[0][0] == "/usr/bin/notify-send"
    assert "--urgency" in calls[0] and "critical" in calls[0]


def test_falls_back_to_gdbus(monkeypatch):
    # notify-send missing, gdbus present.
    monkeypatch.setattr(
        notify.shutil, "which",
        lambda exe: "/usr/bin/gdbus" if exe == "gdbus" else None,
    )
    calls = []
    monkeypatch.setattr(notify, "_run", lambda cmd: calls.append(cmd) or True)
    assert notify.notify("summary", "body") is True
    assert calls[0][0] == "/usr/bin/gdbus"
    assert "org.freedesktop.Notifications" in calls[0]
