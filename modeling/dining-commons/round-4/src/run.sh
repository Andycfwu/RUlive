#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews bridge
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" TMPDIR="$PWD/.work/"
shasum -a 256 -c baseline.sha256
python src/evidence.py
python src/survey.py >survey.txt
python src/form.py >.work/edges
python src/terrain.py >grade.txt
python src/canopy.py
python src/hall.py
python bridge/build.py
bash src/test.sh
bash src/shots.sh
python src/report.py >review.txt
shasum -a 256 -c baseline.sha256
shasum -a 256 -c exports.sha256
