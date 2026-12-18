#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p previews .work
export PYTHONDONTWRITEBYTECODE=1
python src/survey.py | tee survey.txt
python src/block.py
cp .work/levels.png previews/levels.png
python src/fit.py | tee fit.txt
python src/build.py
python src/check.py | tee checks.txt
node src/validate.cjs
node src/view.cjs first-
node src/view.cjs
