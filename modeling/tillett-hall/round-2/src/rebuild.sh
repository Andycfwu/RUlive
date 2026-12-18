#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
mkdir -p .work previews studies
export MPLCONFIGDIR="$PWD/.work/mpl" PYTHONDONTWRITEBYTECODE=1
P=../../../phase-2/build/env/bin/python
shasum -a 256 -c baseline.sha256 >.work/baseline.log
"$P" src/identity.py
"$P" src/survey.py
"$P" src/evaluate.py

"$P" src/model.py block
"$P" src/model.py
"$P" src/study.py
"$P" src/check.py
"$P" src/patches.py
"$P" src/faces.py
"$P" src/maps.py
"$P" src/sections.py
"$P" ../../round-6/follow-up/check.py 4146 ../round-1/model.glb > prior-overlap.json
"$P" ../../round-6/follow-up/check.py 4146 model.glb > overlaps.json
node src/validate.cjs
node src/host.cjs before
node src/host.cjs
node src/render.cjs before
node src/render.cjs
for key in Glance Soffit Top; do
 ffmpeg -loglevel error -y -framerate 12 -i ".work/${key}B%02d.png" -framerate 12 -i ".work/${key}A%02d.png" -filter_complex hstack=inputs=2 -pix_fmt yuv420p -crf 16 "previews/$key.mp4"
done
node src/test.cjs
