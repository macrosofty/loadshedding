#!/usr/bin/env bash
# Install (or upgrade) the Load-Shedding Aware Plasma applet for the current user.
#
# Prefers kpackagetool6 so Plasma registers the widget cleanly; falls back to a
# plain copy into the user plasmoid dir if the tool isn't around. Best-effort —
# it won't pretend to have succeeded if neither path works.
set -euo pipefail

HERE="$(cd "$(dirname "$0")/.." && pwd)"
PKG="$HERE/plasmoid"
ID="org.macrosofty.loadshedding"

[ -f "$PKG/metadata.json" ] || { echo "No plasmoid package at $PKG" >&2; exit 1; }

if command -v kpackagetool6 >/dev/null 2>&1; then
    if kpackagetool6 --type Plasma/Applet --show "$ID" >/dev/null 2>&1; then
        kpackagetool6 --type Plasma/Applet --upgrade "$PKG"
    else
        kpackagetool6 --type Plasma/Applet --install "$PKG"
    fi
    echo "Installed $ID. Add 'Load-Shedding Aware' from the widget list."
else
    DEST="${XDG_DATA_HOME:-$HOME/.local/share}/plasma/plasmoids/$ID"
    echo "kpackagetool6 not found — copying to $DEST"
    mkdir -p "$DEST"
    cp -r "$PKG/." "$DEST/"
    echo "Done. Restart plasmashell (or log out/in) to pick it up."
fi
