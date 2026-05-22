# Roadmap — Load-Shedding Aware

Status as of 2026-05-22. Newest at the top.

## Done

- [x] Project scaffolded from the Macrosofty template.

## Scope — items folded into this project

Sliced from the master value-adds roadmap on 2026-05-22. Full verbatim text in [`docs/concept.md`](docs/concept.md).

- **#29: Load-shedding aware **[Mzansi]**** (primary)

## Stack (decided 2026-05-22)

- **Engine: Python**, pure stdlib core (no runtime deps). Reuses the family
  idiom and AppHelperThingy's `python-build-standalone` AppImage path, minus
  the GTK/WebKit chain — the warner is a poller, not a webview.
- **Surface: both** a headless daemon + freedesktop notifications (works on
  any Linux/DE) **and** a Plasma applet (the always-visible KDE surface). The
  applet reads the same cached schedule the daemon writes — one engine, two
  faces.
- **Delivery:** type-2 AppImage `Loadshedding-x86_64.AppImage` (binary
  `loadshedding`) + `SHA256SUMS`, matching `config/satellites.toml`.
- **Public split: two repos.** `scripts/publish-to-public.sh` mirrors scrubbed
  source → `macrosofty/loadshedding`; AppImage releases go to
  `macrosofty/loadshedding-releases` via a separate `gh release` flow.
- **API quota:** the EskomSePush free tier is ~50 calls/day. The engine
  fetches the area schedule, caches it, and works off the cache — refetching
  on a throttle, never per-tick. Quota is checked via `/allowance`.
- **API key:** user-supplied, stored in `~/.config/loadshedding/config.toml`
  (mode 0600). Never in the repo, never logged.

## Tier 1 — minimum shippable

The honest MVP: *know your area's schedule and warn before the next slot.*

- [x] **Engine core** — config + EskomSePush client (`area` / `status` /
      `areas_search` / `allowance`) + schedule logic (next slot, minutes-until,
      active-now).
- [x] **`loadshedding` CLI** — `setup` (paste key, pick area), `status`
      (human + `--json`), `areas <search>`, `allowance`.
- [x] **Quota-aware schedule cache** — one fetch feeds many ticks; refetch past
      a TTL; degrades to a stale copy (flagged) when EskomSePush is unreachable.
- [x] **Early-warning notifications** — `loadshedding check` warns once per slot
      via a freedesktop notification ("Loadshed in 23 min — Stage 2"),
      best-effort `notify-send`→`gdbus`→honest no-op; `loadshedding enable`
      installs a systemd *user* timer that ticks every 5 min.
- [x] **Plasma applet** — Plasma 6 plasmoid (`plasmoid/`) showing the next slot
      with a live countdown; reads `loadshedding status --json`, so the CLI's
      cache still owns the quota. Install with `scripts/install-plasmoid.sh`.
      _(Code + contract verified; live-tested on a Plasma session still pending.)_
- [x] **AppImage + release flow (scripted)** — thin `scripts/build-appimage.sh`
      (bundled Python + our package, `packaging/AppRun` + `.desktop` + icon) →
      `Loadshedding-x86_64.AppImage` + `SHA256SUMS`; `scripts/release.sh` builds,
      tags, and publishes to `macrosofty/loadshedding-releases`. _(Scripts ready
      and syntax-checked; the first real build + publish is a maintainer run on a
      networked box.)_
- [ ] **Ship v0.1.0** — run `release.sh`, then flip `enabled = true` +
      `version = "v0.1.0"` in macrosofty's `config/satellites.toml`. The
      remaining operational step.

## Tier 2 — make it actually nice

> Quality-of-life and polish. The features that move it from "works"
> to "people want to use it."

- [ ] Lead-time + quiet-hours config (warn 15/30/60 min ahead; mute overnight).
- [ ] "Save your work" nudge — a notification action that's honest about what
      it can and can't do (warn + offer, never reach into apps uninvited).
- [ ] Multiple saved areas (home + work) with a quick switch.
- [ ] First-run setup wizard surfaced from the applet, not just the CLI.

## Tier 3 — stretch

> Things you'd love to ship but that are not on the critical path.

- [ ] Auto-queue heavy tasks for online windows (pause/resume large downloads
      or updates around a slot). Big surface, careful scope — opt-in per task,
      never silent.
- [ ] GPS area auto-detect via `areas_nearby` (with explicit consent).

## New ideas (brainstorm)

> Loose pile. Not committed; pull what feels right next session.

- Calendar export (`.ics`) of upcoming slots for the week.
- A `loadshedding wait` helper for scripts ("block until the grid's back").

## Won't do

> The deliberate-no list. Worth writing down so the same proposals
> don't keep coming back.

- Telemetry / accounts / cloud sync. Local-first, period.
- **Reaching into apps to force-save documents.** The concept floated
  auto-saving open documents; we won't poke other apps' internals or fake
  keystrokes. We warn early and let the user (or their app's own autosave) do
  the saving. Honest about the boundary.
- Bundling our own load-shedding schedule data. EskomSePush is the source of
  truth; we don't scrape or second-guess it.
