"""The ``loadshedding`` command.

Subcommands:
  setup            paste your API key, pick your area, save settings
  status           what's the grid doing — next slot, countdown (--json too)
  check            warn if a slot is due soon (what the timer runs)
  enable/disable   install or remove the systemd user timer
  areas <text>     find your area's id by name
  allowance        how much of today's API quota you've used

Voice: dry and friendly. We report and warn; we don't nag.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from loadshedding import __version__, cache, config, notify, service, state, text
from loadshedding.schedule import due_warning, outlook
from loadshedding.sepush import AuthError, QuotaError, SePushClient, SePushError


def _require_complete(cfg: config.Config) -> bool:
    if not cfg.is_complete:
        print("Not set up yet — run `loadshedding setup` first.", file=sys.stderr)
        return False
    return True


# ── status ────────────────────────────────────────────────────────────────
def cmd_status(args: argparse.Namespace) -> int:
    cfg = config.load()
    if not _require_complete(cfg):
        return 1
    client = SePushClient(cfg.token)
    cached = cache.get_area(client, cfg.area_id, ttl_minutes=cfg.cache_ttl_minutes)
    view = outlook(cached.payload, now=datetime.now(timezone.utc))
    if args.json:
        print(json.dumps(text.json_status(view), indent=2))
    else:
        print(text.human_status(view))
        if cached.stale:
            print("(working from a cached schedule — couldn't reach EskomSePush just now.)")
    return 0


# ── check (the timer's job) ──────────────────────────────────────────────────
def cmd_check(args: argparse.Namespace) -> int:
    cfg = config.load()
    if not _require_complete(cfg):
        return 1
    client = SePushClient(cfg.token)
    now = datetime.now(timezone.utc)
    cached = cache.get_area(client, cfg.area_id, ttl_minutes=cfg.cache_ttl_minutes, now=now)
    view = outlook(cached.payload, now=now)

    slot = due_warning(
        view,
        lead_minutes=cfg.lead_minutes,
        already_warned_start=state.read_last_warned(),
    )
    if slot is None:
        if args.verbose:
            print(text.human_status(view))
        return 0

    summary, body = text.warning_text(slot, view)
    sent = notify.notify(summary, body, urgency="critical")
    state.write_last_warned(slot.start.isoformat())
    if args.verbose:
        print(f"{'notified' if sent else 'no notifier available'}: {summary} — {body}")
    return 0


# ── enable / disable ─────────────────────────────────────────────────────────
def cmd_enable(args: argparse.Namespace) -> int:
    cfg = config.load()
    if not _require_complete(cfg):
        return 1
    unit_dir, started = service.enable()
    print(f"Installed timer units in {unit_dir}.")
    if started:
        print("Timer enabled — you'll get a heads-up before each slot.")
    else:
        print(
            "Units written, but systemctl wasn't available to start the timer.\n"
            f"Start it yourself: systemctl --user enable --now {service.TIMER_NAME}",
            file=sys.stderr,
        )
    return 0


def cmd_disable(args: argparse.Namespace) -> int:
    service.disable()
    print("Timer stopped and units removed.")
    return 0


# ── areas ─────────────────────────────────────────────────────────────────
def cmd_areas(args: argparse.Namespace) -> int:
    cfg = config.load()
    if not cfg.token:
        print("Need a token to search — run `loadshedding setup` first.", file=sys.stderr)
        return 1
    client = SePushClient(cfg.token)
    results = client.areas_search(args.text)
    if not results:
        print(f"No areas matched '{args.text}'. Try a suburb or town name.")
        return 0
    for area in results:
        print(f"  {area.get('id', '?'):<28} {area.get('name', '?')}  ·  {area.get('region', '')}")
    print("\nSet one with `loadshedding setup`.")
    return 0


# ── allowance ────────────────────────────────────────────────────────────────
def cmd_allowance(args: argparse.Namespace) -> int:
    cfg = config.load()
    if not cfg.token:
        print("Need a token first — run `loadshedding setup`.", file=sys.stderr)
        return 1
    client = SePushClient(cfg.token)
    quota = client.allowance()
    print(
        f"API calls today: {quota.get('count', '?')} of {quota.get('limit', '?')} "
        f"({quota.get('type', 'daily')})."
    )
    return 0


# ── setup ─────────────────────────────────────────────────────────────────
def cmd_setup(args: argparse.Namespace) -> int:
    print("Load-Shedding Aware — setup")
    print("Get a free API key at https://eskomsepush.gumroad.com/l/api\n")
    try:
        token = input("Paste your EskomSePush API token: ").strip()
        if not token:
            print("No token entered — nothing saved.", file=sys.stderr)
            return 1

        client = SePushClient(token)
        try:
            client.allowance()  # a free call that doubles as a token check
        except AuthError:
            print("That token was rejected. Double-check and try again.", file=sys.stderr)
            return 1

        cfg = config.Config(token=token)
        query = input("Search your area (suburb or town): ").strip()
        if query:
            results = client.areas_search(query)
            if not results:
                print(f"No match for '{query}'. You can set the area later with `setup`.")
            else:
                for i, area in enumerate(results[:10], 1):
                    print(f"  {i}. {area.get('name', '?')}  ·  {area.get('region', '')}")
                pick = input("Pick a number (Enter to skip): ").strip()
                if pick.isdigit() and 1 <= int(pick) <= min(len(results), 10):
                    chosen = results[int(pick) - 1]
                    cfg.area_id = chosen.get("id", "")
                    cfg.area_name = chosen.get("name", "")

        path = config.save(cfg)
        print(f"\nSaved to {path} (private, 0600).")
        if cfg.is_complete:
            print("You're set. Try `loadshedding status`, then `loadshedding enable`.")
        else:
            print("Token saved; no area yet. Run `setup` again to pick one.")
        return 0
    except (KeyboardInterrupt, EOFError):
        print("\nCancelled — nothing saved.", file=sys.stderr)
        return 130


# ── dispatch ─────────────────────────────────────────────────────────────────
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="loadshedding",
        description="Know when load shedding hits your address, and get warned early.",
    )
    parser.add_argument("--version", action="version", version=f"loadshedding {__version__}")
    sub = parser.add_subparsers(dest="command")

    p_status = sub.add_parser("status", help="what's the grid doing right now")
    p_status.add_argument("--json", action="store_true", help="machine-readable output")
    p_status.set_defaults(func=cmd_status)

    p_check = sub.add_parser("check", help="warn if a slot is due soon (the timer's job)")
    p_check.add_argument("-v", "--verbose", action="store_true", help="print what it decided")
    p_check.set_defaults(func=cmd_check)

    p_enable = sub.add_parser("enable", help="install the systemd user timer")
    p_enable.set_defaults(func=cmd_enable)

    p_disable = sub.add_parser("disable", help="remove the systemd user timer")
    p_disable.set_defaults(func=cmd_disable)

    p_areas = sub.add_parser("areas", help="find your area's id by name")
    p_areas.add_argument("text", help="suburb or town to search for")
    p_areas.set_defaults(func=cmd_areas)

    p_allow = sub.add_parser("allowance", help="how much API quota you've used today")
    p_allow.set_defaults(func=cmd_allowance)

    p_setup = sub.add_parser("setup", help="paste your API key and pick your area")
    p_setup.set_defaults(func=cmd_setup)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 0
    try:
        return args.func(args)
    except (QuotaError, AuthError, SePushError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
