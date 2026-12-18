#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$PWD/.work/mpl" PYTHONPATH=src
mkdir -p .work previews studies
P=../../../phase-2/build/env/bin/python
shasum -a 256 -c baseline.sha256 > .work/base
"$P" src/flight.py
"$P" src/identity.py
"$P" src/register.py
"$P" src/model.py
"$P" src/model.py --study
node src/host.cjs RUL_TILLETT
for step in measure sections field plan; do "$P" "src/$step.py"; done
"$P" ../../round-6/follow-up/check.py 4146 model.glb > overlaps.json
node src/validate.cjs
node src/render.cjs
ffmpeg -loglevel error -y -framerate 3 -i previews/Move%d-prior.jpg -framerate 3 -i previews/Move%d-new.jpg -filter_complex hstack=inputs=2 -pix_fmt yuv420p -crf 16 previews/Move.mp4
"$P" src/gallery.py
node src/verify.cjs
