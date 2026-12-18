#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p previews/motion .work
export PYTHONDONTWRITEBYTECODE=1
(cd .. && shasum -a 256 -c round-3/round2.sha256)
python src/survey.py | tee survey.txt
python src/block.py
cp .work/levels.png previews/levels.png
node src/contact.cjs | tee contact.txt
python src/build.py
python src/check.py | tee checks.txt
node src/validate.cjs
node src/view.cjs before >before.log
node src/view.cjs after >after.log
python src/motion.py | tee motion.txt
python src/evidence.py
(cd .. && shasum -a 256 -c round-3/round2.sha256)
node src/review.cjs
