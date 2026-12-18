#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p previews .work
export PYTHONDONTWRITEBYTECODE=1
python src/survey.py | tee survey.txt
python src/block.py
python src/build.py --block
node src/view.cjs block-
python src/build.py
python src/check.py | tee checks.txt
node src/view.cjs
cp .work/levels.png previews/levels.png
