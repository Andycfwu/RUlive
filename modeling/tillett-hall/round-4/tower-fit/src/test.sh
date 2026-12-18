#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews studies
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
