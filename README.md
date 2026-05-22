# Load-Shedding Aware

Knows when load shedding hits your address (Eskom Sepush) and queues heavy tasks for online windows, saving and warning early. Opt-in, SA-specific.

A Macrosofty satellite project. Local-first, no telemetry, no
accounts. Apache-2.0.

## Status

Early. The engine works — it knows your area's schedule and tells you
what the grid's doing. Notifications, the Plasma applet, and the AppImage
are next on the [roadmap](./ROADMAP.md).

## What it does

You give it your EskomSePush API key and your area. It asks when your
address is next scheduled to go dark and tells you — before it happens.
No telemetry, no account, no cloud. It talks to one service (EskomSePush)
and writes one private settings file; nothing else leaves your machine.

```
$ loadshedding status
Milnerton (8): Stage 2 at 20:00 — in 3h.
```

## Install

Once the first release ships, Load-Shedding Aware comes bundled with the
Macrosofty editions — no install step. Standalone, it's a single
`Loadshedding-x86_64.AppImage` (binary `loadshedding`); grab it from the
releases mirror, `chmod +x`, and run. Until then, run from source below.

## Run from source

Needs Python 3.11+ (for `tomllib`). No third-party dependencies.

```sh
python -m loadshedding setup      # paste your key, pick your area
python -m loadshedding status     # what's the grid doing?
python -m loadshedding status --json
python -m loadshedding areas "milnerton"
python -m loadshedding allowance  # how much API quota you've used today
```

Get a free API key from [EskomSePush](https://eskomsepush.gumroad.com/l/api).
Your key lives in `~/.config/loadshedding/config.toml` (mode 0600) — it's
never committed and never logged.

### Get warned automatically

```sh
python -m loadshedding enable    # installs a systemd user timer
```

The timer runs `loadshedding check` every few minutes and pops a notification
before a slot ("Loadshed in 23 min — Stage 2"), once per slot. `disable`
removes it. Notifications are best-effort (`notify-send`, then `gdbus`); if
neither is around it no-ops quietly rather than pretending.

### KDE Plasma widget

On Plasma 6 you can add a panel widget with a live countdown:

```sh
scripts/install-plasmoid.sh      # then add "Load-Shedding Aware" from the widget list
```

It reads the same cached schedule the CLI does, so it costs no extra API quota.

Run the tests with `pytest` (no key needed; they run against recorded
responses).

## Honest limitations

- **South Africa only.** It's built around EskomSePush; there's no grid
  data for anywhere else, and we don't pretend otherwise.
- **You bring the key.** The free tier is rate-limited (~50 calls/day), so
  the engine caches and works off the schedule rather than polling live.
- **It warns; it doesn't reach into your apps.** It won't force-save your
  documents or fake keystrokes. It tells you early and lets you (or your
  app's own autosave) do the saving.
- **No schedule of our own.** EskomSePush is the source of truth. We don't
  scrape municipal sites or second-guess it.

## Related

- **Parent project:** [Macrosofty](https://github.com/macrosofty/macrosofty) — the Linux distribution this project ships inside.
- **Sibling project:** [AppHelperThingy](https://github.com/macrosofty/AppHelperThingy) — the reference implementation for what a Macrosofty satellite app looks like.

## License

Apache-2.0. See [`LICENSE`](./LICENSE).
