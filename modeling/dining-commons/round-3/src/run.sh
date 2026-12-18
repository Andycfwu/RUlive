#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews/move bridge studies
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src" TMPDIR="$PWD/.work/"
shasum -a 256 -c baseline.sha256
python src/survey.py >survey.txt
python src/form.py >.work/edges
python src/terrain.py >grade.txt
python src/canopy.py
python src/hall.py
python bridge/build.py
python src/hall.py --study
python ../../round-6/follow-up/check.py 4176 model.glb >overlaps.json
python ../../round-6/follow-up/check.py bridge bridge/model.glb >bridge/overlaps.json
node src/validate.cjs model.glb bridge/model.glb studies/carr-service.glb
python src/check.py >checks.txt
python src/contact.py >contact.txt
python src/preserve.py >preservation.txt
python src/fit.py >fit.txt
python src/trace.py
python src/delta.py >delta.txt
python src/exposure.py >exposure.txt
python src/patches.py
python src/draw.py
python src/ends.py
shasum -a 256 model.glb bridge/model.glb studies/carr-service.glb >exports.sha256
node src/view.cjs before >.work/before.log
node src/view.cjs after >.work/after.log
node src/view.cjs hall roof,bridge-se,bridge-nw,stair,joint-din,court,roof-high >.work/hall.log
node src/view.cjs study carr,stair,service,south >.work/study.log
node src/view.cjs motion >.work/motion.log
node src/review.cjs >review.txt
python src/pixels.py >pixels.txt
shasum -a 256 -c baseline.sha256
shasum -a 256 -c exports.sha256
