#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$PWD/.work/mpl" PYTHONPATH=src
mkdir -p .work views
P=../../../phase-2/build/env/bin/python
shasum -a 256 -c baseline.sha256 > .work/base
for step in flight identity model measure sections field; do
  "$P" "src/$step.py"
done
# measure imports check, reopening the just-written building.
"$P" ../../round-6/follow-up/check.py 4146 model.glb > overlaps.json
node src/validate.cjs
node src/render.cjs
ffmpeg -loglevel error -y -framerate 4 -i views/Move%d-prior.jpg -framerate 4 -i views/Move%d-new.jpg -filter_complex hstack=inputs=2 -pix_fmt yuv420p -crf 16 views/Move.mp4
node src/verify.cjs
