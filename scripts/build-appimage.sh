#!/usr/bin/env bash
# Build a self-contained Load-Shedding Aware AppImage (type 2).
#
# Thin by design: the app is pure-stdlib Python, so we bundle only a
# python-build-standalone runtime + our package — no GTK, no WebKit, no
# linuxdeploy. Two stages:
#
#   1. Fetch tools (appimagetool + python-build-standalone) into
#      $XDG_CACHE_HOME/loadshedding-build/ on first run.
#   2. Assemble the AppDir and pack with appimagetool →
#      build/dist/Loadshedding-x86_64.AppImage + SHA256SUMS.
#
# Usage: scripts/build-appimage.sh
set -euo pipefail

# ── Pinned versions (bump together) ────────────────────────────────────
PY_VERSION="3.13.13"
PBS_TAG="20260510"
PBS_FILE="cpython-${PY_VERSION}+${PBS_TAG}-x86_64-unknown-linux-gnu-install_only.tar.gz"
PBS_URL="https://github.com/astral-sh/python-build-standalone/releases/download/${PBS_TAG}/${PBS_FILE}"
APPIMAGETOOL_URL="https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage"

# ── Layout ─────────────────────────────────────────────────────────────
SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
CACHE_DIR="${XDG_CACHE_HOME:-$HOME/.cache}/loadshedding-build"
BUILD_DIR="$SRC_DIR/build"
APPDIR="$BUILD_DIR/AppDir"
OUT_DIR="$BUILD_DIR/dist"
OUT_NAME="Loadshedding-x86_64.AppImage"

say() { printf '\033[1;36m==>\033[0m %s\n' "$*" >&2; }

# ── 1. Fetch tools on first run ────────────────────────────────────────
mkdir -p "$CACHE_DIR"

APPIMAGETOOL="$CACHE_DIR/appimagetool-x86_64.AppImage"
if [ ! -x "$APPIMAGETOOL" ]; then
  say "Fetching appimagetool"
  curl -fL "$APPIMAGETOOL_URL" -o "$APPIMAGETOOL"
  chmod +x "$APPIMAGETOOL"
fi

PBS_TAR="$CACHE_DIR/$PBS_FILE"
if [ ! -f "$PBS_TAR" ]; then
  say "Fetching python-build-standalone $PY_VERSION"
  curl -fL "$PBS_URL" -o "$PBS_TAR"
fi

# ── 2. Assemble the AppDir ─────────────────────────────────────────────
say "Resetting build dir"
rm -rf "$BUILD_DIR"
mkdir -p "$APPDIR/opt" "$APPDIR/opt/loadshedding" \
         "$APPDIR/usr/share/applications" \
         "$APPDIR/usr/share/icons/hicolor/scalable/apps" \
         "$OUT_DIR"

say "Extracting bundled Python"
# install_only tarballs unpack as ./python/...
tar -xzf "$PBS_TAR" -C "$APPDIR/opt/"
PY_BIN="$APPDIR/opt/python/bin/python3"
[ -x "$PY_BIN" ] || { echo "FAIL: bundled python not at $PY_BIN" >&2; exit 1; }

say "Copying source (package + VERSION)"
cp -r "$SRC_DIR/loadshedding" "$APPDIR/opt/loadshedding/loadshedding"
cp "$SRC_DIR/VERSION" "$APPDIR/opt/loadshedding/VERSION"
# Drop bytecode caches — smaller squashfs, no stale-pyc surprises across hosts.
find "$APPDIR/opt/loadshedding" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
find "$APPDIR/opt/python/lib" -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true

say "Installing AppRun + .desktop + icon"
install -m 0755 "$SRC_DIR/packaging/AppRun" "$APPDIR/AppRun"
install -m 0644 "$SRC_DIR/packaging/loadshedding.desktop" "$APPDIR/loadshedding.desktop"
install -m 0644 "$SRC_DIR/packaging/loadshedding.desktop" "$APPDIR/usr/share/applications/loadshedding.desktop"
install -m 0644 "$SRC_DIR/branding/icons/loadshedding.svg" "$APPDIR/loadshedding.svg"
install -m 0644 "$SRC_DIR/branding/icons/loadshedding.svg" "$APPDIR/usr/share/icons/hicolor/scalable/apps/loadshedding.svg"
ln -sf loadshedding.svg "$APPDIR/.DirIcon"

# ── 3. Pack ────────────────────────────────────────────────────────────
# APPIMAGE_EXTRACT_AND_RUN=1 lets appimagetool work without FUSE (containers,
# minimal CI, atomic distros).
say "Running appimagetool"
APPIMAGE_EXTRACT_AND_RUN=1 ARCH=x86_64 \
  "$APPIMAGETOOL" --no-appstream "$APPDIR" "$OUT_DIR/$OUT_NAME"

say "Generating SHA256SUMS"
( cd "$OUT_DIR" && sha256sum "$OUT_NAME" > SHA256SUMS )

say "Done."
ls -lh "$OUT_DIR"
