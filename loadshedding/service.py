"""Install/remove a systemd *user* timer that runs ``loadshedding check``.

We lean on systemd rather than a long-running daemon: the timer ticks every
few minutes and invokes a oneshot ``check``, which survives logout, crashes,
and reboots for free — the upstream tool already solves this, so we use it.
Best-effort: if systemd or ``systemctl`` isn't around we say so and no-op.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

TIMER_NAME = "loadshedding-check.timer"
SERVICE_NAME = "loadshedding-check.service"
DEFAULT_TICK = "5min"


def user_unit_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return Path(base) / "systemd" / "user"


def check_command() -> str:
    """The command the timer should run. Prefer the installed launcher."""
    exe = shutil.which("loadshedding")
    if exe:
        return f"{exe} check"
    # Dev / unusual install: drive the module through the running interpreter.
    return f"{sys.executable} -m loadshedding check"


def service_unit(command: str) -> str:
    return (
        "[Unit]\n"
        "Description=Load-Shedding Aware — check the schedule and warn early\n"
        "After=network-online.target\n"
        "\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"ExecStart={command}\n"
    )


def timer_unit(tick: str = DEFAULT_TICK) -> str:
    return (
        "[Unit]\n"
        "Description=Load-Shedding Aware — periodic schedule check\n"
        "\n"
        "[Timer]\n"
        "OnBootSec=1min\n"
        f"OnUnitActiveSec={tick}\n"
        "Persistent=true\n"
        "\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )


def install_units(unit_dir: Path | None = None, *, command: str | None = None) -> Path:
    unit_dir = unit_dir or user_unit_dir()
    unit_dir.mkdir(parents=True, exist_ok=True)
    (unit_dir / SERVICE_NAME).write_text(service_unit(command or check_command()))
    (unit_dir / TIMER_NAME).write_text(timer_unit())
    return unit_dir


def _systemctl(*args: str) -> bool:
    exe = shutil.which("systemctl")
    if not exe:
        return False
    try:
        subprocess.run([exe, "--user", *args], check=True, timeout=15, capture_output=True)
        return True
    except (subprocess.SubprocessError, OSError):
        return False


def enable() -> tuple[Path, bool]:
    """Write the units, then try to enable + start the timer. Returns (dir, started)."""
    unit_dir = install_units()
    _systemctl("daemon-reload")
    started = _systemctl("enable", "--now", TIMER_NAME)
    return unit_dir, started


def disable() -> bool:
    """Stop + disable the timer and remove the unit files. Returns systemctl ok."""
    ok = _systemctl("disable", "--now", TIMER_NAME)
    unit_dir = user_unit_dir()
    for name in (TIMER_NAME, SERVICE_NAME):
        try:
            (unit_dir / name).unlink()
        except OSError:
            pass
    _systemctl("daemon-reload")
    return ok
