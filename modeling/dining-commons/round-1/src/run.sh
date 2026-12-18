#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews bridge
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/src"
shasum -a 256 -c baseline.sha256
python src/survey.py >survey.txt
python src/form.py >.work/edges
python src/terrain.py >grade.txt
python src/hall.py
python bridge/build.py
node src/validate.cjs model.glb bridge/model.glb
python src/check.py >checks.txt
python src/contact.py >contact.txt
python src/draw.py
python src/context.py
for mode in before hall after
do
 node src/view.cjs "$mode" >.work/"$mode".log
done
node src/view.cjs context carr,south,service,beck >.work/context.log
shasum -a 256 -c baseline.sha256
node src/review.cjs >review.txt
