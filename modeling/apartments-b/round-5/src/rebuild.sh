#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME="$PWD/.work/cache"
export BLENDER_USER_CONFIG="$PWD/.work/config" BLENDER_USER_SCRIPTS="$PWD/.work/scripts"
export PYTHONPATH="$PWD/src:$PWD/../src" PYTHONDONTWRITEBYTECODE=1
export CHROME="${CHROME:-$HOME/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell}"
mkdir -p "$TMPDIR" "$XDG_CACHE_HOME" "$BLENDER_USER_CONFIG" "$BLENDER_USER_SCRIPTS" previews
py=../.work/env/bin/python
shasum -a 256 -c inputs.sha256
cp ../../../master-round-6/assets/Livingston.glb .work/master.glb
if [ "${1:-}" = "--recreate" ]; then
    "$py" src/model.py
fi
if [ "${1:-}" != "--verify" ]; then
    "$py" src/web.py
fi
node src/validate.mjs
"$py" src/check.py >.work/check.log
"$py" src/thresholds.py
"$py" src/contacts.py
"$py" src/details.py
node src/assembly.cjs RUL_B ../round-4/model.glb
"$py" src/preserve.py
if [ "${CAPTURE:-0}" = 1 ]; then
    "$py" src/context.py
    node src/review.mjs --before
    node src/review.mjs
    "$py" src/pixels.py
    node src/gallery.mjs
fi
shasum -a 256 -c inputs.sha256
