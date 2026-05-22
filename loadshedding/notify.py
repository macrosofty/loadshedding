"""Fire a desktop notification, best-effort.

Tries ``notify-send``; falls back to ``gdbus`` against
org.freedesktop.Notifications; if neither is around, no-ops honestly
(returns ``False``) rather than pretending it warned the user.
"""
from __future__ import annotations

import shutil
import subprocess

APP_NAME = "Load-Shedding Aware"
DEFAULT_ICON = "loadshedding"
_TIMEOUT = 10


def notify(
    summary: str,
    body: str = "",
    *,
    urgency: str = "normal",
    icon: str = DEFAULT_ICON,
) -> bool:
    """Show a notification. Returns True if a backend accepted it."""
    return _notify_send(summary, body, urgency, icon) or _gdbus(summary, body, icon)


def _run(cmd: list[str]) -> bool:
    try:
        subprocess.run(cmd, check=True, timeout=_TIMEOUT, capture_output=True)
        return True
    except (subprocess.SubprocessError, OSError):
        return False


def _notify_send(summary: str, body: str, urgency: str, icon: str) -> bool:
    exe = shutil.which("notify-send")
    if not exe:
        return False
    cmd = [exe, "--app-name", APP_NAME, "--urgency", urgency]
    if icon:
        cmd += ["--icon", icon]
    cmd += [summary, body]
    return _run(cmd)


def _gdbus(summary: str, body: str, icon: str) -> bool:
    exe = shutil.which("gdbus")
    if not exe:
        return False
    cmd = [
        exe, "call", "--session",
        "--dest", "org.freedesktop.Notifications",
        "--object-path", "/org/freedesktop/Notifications",
        "--method", "org.freedesktop.Notifications.Notify",
        APP_NAME, "0", icon or "", summary, body, "[]", "{}", "5000",
    ]
    return _run(cmd)
