#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews site-study
export PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/.work/" PYTHONPATH="$PWD/src"
shasum -a 256 -c baseline.sha256
node src/baseline.cjs >baseline.txt
python src/intake.py >.work/hashes
python src/survey.py >survey.txt
python src/block.py
python src/scan.py >registration.txt
python src/controls.py
python src/build.py
python src/terrace.py
node src/contact.cjs >contact.txt
node src/validate.cjs
python src/check.py >checks.txt
python ../../round-6/follow-up/check.py bridge model.glb >overlaps.json
for mode in before after; do node src/view.cjs "$mode" >".work/$mode.log"; done
node src/view.cjs site patio,balcony-detail,patio-left,patio-right,guard,03-balcony,oblique,oblique2 >.work/site.log
python src/report.py >review.txt
shasum -a 256 model.glb site-study/patio.glb >exports.sha256
shasum -a 256 -c baseline.sha256
