#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews
export PYTHONDONTWRITEBYTECODE=1
shasum -a 256 -c baseline.sha256
python src/survey.py >survey.txt
python src/block.py
python src/registration.py >registration.txt
python src/stations.py
python src/shots.py
node src/contact.cjs >contact.txt
python src/build.py
python src/check.py >checks.txt
node src/validate.cjs
python src/plan.py
node src/view.cjs before >.work/before.log
node src/view.cjs after >.work/after.log
node src/view.cjs proposal match-entry,match-angle,match-profile,match-front,match-wall,master,passage,threshold >.work/proposal.log
shasum -a 256 -c baseline.sha256
node src/review.cjs >review.txt
