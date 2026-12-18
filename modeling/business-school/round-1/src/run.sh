#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p .work/{tmp,mpl,cache,config,scripts} previews
export PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME="$PWD/.work/cache" MPLCONFIGDIR="$PWD/.work/mpl"
export BLENDER_USER_CONFIG="$PWD/.work/config" BLENDER_USER_SCRIPTS="$PWD/.work/scripts"
PY=${PY:-"$PWD/../../apartments-b/.work/env/bin/python"}
export CHROME=${CHROME:-"$HOME/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell"}
"$PY" src/frame.py
"$PY" src/context.py
"$PY" src/build.py --block > .work/block.log
"$PY" src/plates.py --block
node src/review.cjs --block
"$PY" src/build.py > .work/detail.log
node src/validate.cjs
"$PY" src/check.py
"$PY" src/plates.py
node src/review.cjs
node src/gallery-check.cjs
"$PY" src/editor-check.py
