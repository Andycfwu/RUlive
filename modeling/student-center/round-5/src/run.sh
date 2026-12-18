#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews studies
export PYTHONDONTWRITEBYTECODE=1
shasum -a 256 -c baseline.sha256
python src/survey.py >survey.txt
python src/block.py
python src/controls.py
node src/contact.cjs | tee contact.txt
python src/build.py
python src/build.py --study
node src/validate.cjs
python src/check.py >checks.txt
python src/check.py --study >studies/checks.txt
for mode in before after study; do
  node src/view.cjs "$mode" >".work/$mode.log"
done
python src/measure.py
node src/review.cjs >review.txt
shasum -a 256 -c baseline.sha256
