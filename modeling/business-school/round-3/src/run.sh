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
cp ../../../master-round-6/assets/Livingston.glb .work/master.glb
node src/assembly.cjs RUL_RBS ../round-2/model.glb
"$PY" src/reconcile.py
"$PY" src/fit.py
"$PY" src/plates.py
cp previews/Plan.png previews/Overlay.png
node src/review.cjs --before
node src/review.cjs
"$PY" src/gallery.py "100 Rock" Beck BeckDetail Notch Feet Soffit RoadNE RoadSW Street ParkingScreen Court Entry Slot SlotShift Aerial
