#!/usr/bin/env bash
# Cut a Load-Shedding Aware release.
#
# Builds the AppImage and publishes it to the PUBLIC release-mirror repo
# macrosofty/loadshedding-releases (created public on first run if missing),
# tagged vX.Y.Z with a SHA256SUMS alongside — exactly what the Macrosofty
# satellite registry pulls. The private workspace is tagged too (and pushed
# if it has an origin) for traceability.
#
# Usage:
#   scripts/release.sh 0.1.0 [notes-file]
#
# Requirements: git, gh (authenticated), a clean working tree, network.
set -euo pipefail

ORG="macrosofty"
RELEASES_REPO="${ORG}/loadshedding-releases"
ARTIFACT="Loadshedding-x86_64.AppImage"

VERSION="${1:-}"
NOTES_FILE="${2:-}"

# --- Preflight ---------------------------------------------------------
[ -n "$VERSION" ] || { echo "Usage: $0 X.Y.Z [notes-file]" >&2; exit 1; }
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] \
  || { echo "release.sh: '$VERSION' is not X.Y.Z semver." >&2; exit 1; }
[ -z "$NOTES_FILE" ] || [ -f "$NOTES_FILE" ] \
  || { echo "release.sh: notes file '$NOTES_FILE' not found." >&2; exit 1; }

for tool in git gh; do
  command -v "$tool" >/dev/null 2>&1 \
    || { echo "release.sh: required tool '$tool' not in PATH." >&2; exit 1; }
done
gh auth status >/dev/null 2>&1 \
  || { echo "release.sh: not logged in to gh (run: gh auth login)." >&2; exit 1; }

REPO_ROOT="$(git rev-parse --show-toplevel)"
cd "$REPO_ROOT"
[ -z "$(git status --porcelain)" ] \
  || { echo "release.sh: working tree is dirty. Commit or stash first." >&2; git status --short >&2; exit 1; }

TAG="v$VERSION"

if gh release view "$TAG" --repo "$RELEASES_REPO" >/dev/null 2>&1; then
  echo "release.sh: $TAG is already released in $RELEASES_REPO." >&2
  exit 1
fi

# --- Bump VERSION + commit + tag (private workspace) -------------------
echo "▸ Bumping VERSION → $VERSION"
echo "$VERSION" > VERSION
git add VERSION
git commit -m "chore(release): $TAG"
git tag -a "$TAG" -m "Load-Shedding Aware $TAG"

BRANCH="$(git rev-parse --abbrev-ref HEAD)"
if git remote get-url origin >/dev/null 2>&1; then
  echo "▸ Pushing $BRANCH + $TAG to workspace origin"
  git push origin "$BRANCH"
  git push origin "$TAG"
else
  echo "  (no workspace 'origin' remote — tag stays local)"
fi

# --- Build the AppImage ------------------------------------------------
echo "▸ Building the AppImage"
scripts/build-appimage.sh
DIST="$REPO_ROOT/build/dist"
[ -f "$DIST/$ARTIFACT" ]   || { echo "release.sh: build produced no $ARTIFACT" >&2; exit 1; }
[ -f "$DIST/SHA256SUMS" ]  || { echo "release.sh: build produced no SHA256SUMS" >&2; exit 1; }

# --- Ensure the public release-mirror repo exists ----------------------
if ! gh repo view "$RELEASES_REPO" >/dev/null 2>&1; then
  echo "▸ public repo $RELEASES_REPO missing — creating (public)"
  gh repo create "$RELEASES_REPO" --public --add-readme \
    --description "Public release mirror for Load-Shedding Aware (a Macrosofty satellite). Binaries only."
fi

# --- Publish the release -----------------------------------------------
echo "▸ Creating release $TAG in $RELEASES_REPO"
if [ -n "$NOTES_FILE" ]; then
  gh release create "$TAG" "$DIST/$ARTIFACT" "$DIST/SHA256SUMS" \
    --repo "$RELEASES_REPO" --title "Load-Shedding Aware $TAG" --notes-file "$NOTES_FILE"
else
  gh release create "$TAG" "$DIST/$ARTIFACT" "$DIST/SHA256SUMS" \
    --repo "$RELEASES_REPO" --title "Load-Shedding Aware $TAG" --generate-notes
fi

echo "✓ $TAG released to https://github.com/$RELEASES_REPO"
echo
echo "Next:"
echo "  1. Mirror scrubbed source:  scripts/publish-to-public.sh --push"
echo "  2. In macrosofty-workspace/config/satellites.toml, [satellite.loadshedding]:"
echo "       enabled = true ; version = \"$TAG\""
