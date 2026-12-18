#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p .work/{tmp,cache,mpl,config,scripts} previews
export PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME="$PWD/.work/cache" MPLCONFIGDIR="$PWD/.work/mpl" BLENDER_USER_CONFIG="$PWD/.work/config" BLENDER_USER_SCRIPTS="$PWD/.work/scripts"
export CHROME="${CHROME:-$HOME/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell}"
py=../../apartments-b/.work/env/bin/python
geo=../../../phase-2/build/env/bin/python
"$geo" -B src/survey.py
"$geo" -B src/walks.py
"$py" src/build.py --block
"$py" src/build.py
"$py" src/editor-check.py
node src/validate.cjs
"$py" src/check.py
"$py" src/host.py
"$py" src/bays.py
"$py" src/independent.py
"$py" src/plates.py
"$py" src/context.py
node src/review.cjs --block
node src/review.cjs
"$py" src/gallery.py
