#!/bin/bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$PWD/.work/mpl" PYTHONPATH=src
../../../phase-2/build/env/bin/python src/section.py
ffmpeg -loglevel error -y -framerate 3 -i previews/Move%d-prior.jpg -framerate 3 -i previews/Move%d-new.jpg -filter_complex hstack=inputs=2 -pix_fmt yuv420p -crf 16 previews/Move.mp4
.work/env/bin/python src/gallery.py
node src/verify.cjs
