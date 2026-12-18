#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p .work/{tmp,mpl,cache,config,scripts} previews
export PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/.work/tmp" XDG_CACHE_HOME="$PWD/.work/cache" MPLCONFIGDIR="$PWD/.work/mpl"
export BLENDER_USER_CONFIG="$PWD/.work/config" BLENDER_USER_SCRIPTS="$PWD/.work/scripts"
PY=${PY:-"$PWD/../../apartments-b/.work/env/bin/python"}
export CHROME=${CHROME:-"$HOME/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell"}
export CHROMIUM="$CHROME"
"$PY" src/frame.py
"$PY" src/context.py
"$PY" src/build.py > .work/detail.log
node src/validate.cjs
"$PY" src/editor-check.py
"$PY" src/check.py
for stage in before after; do
    file=model.glb; output=overlaps.json
    if [[ $stage == before ]];then file=../round-1/model.glb;output=before-overlaps.json;fi
    "$PY" ../../round-6/follow-up/check.py 4181 "$file" > "$output"
done
"$PY" src/reconcile.py
"$PY" src/plates.py
node src/capture.cjs before
node src/capture.cjs after
node src/review.cjs
node src/gallery-check.cjs
