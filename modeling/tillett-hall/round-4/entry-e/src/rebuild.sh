#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src MPLCONFIGDIR="$PWD/.work/mpl"
P=../../../../phase-2/build/env/bin/python
shasum -a 256 -c baseline.sha256 > .work/check
"$P" src/model.py
shasum -a 256 model.glb > .work/repeat
"$P" src/model.py
shasum -a 256 -c .work/repeat
node src/validate.cjs
node src/host.cjs RUL_TILLETT
"$P" src/measure.py >.work/stats
"$P" src/route.py >.work/route
"$P" ../../../round-6/follow-up/check.py 4146 model.glb > overlaps.json
node src/render.cjs >.work/views
ffmpeg -y -loglevel error -framerate 4 -i previews/Move%d-new.jpg -pix_fmt yuv420p -crf 16 previews/Move.mp4
"$P" src/gallery.py
node src/verify.cjs
