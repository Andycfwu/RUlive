#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build assets previews audit
PYTHON=${PYTHON:-../phase-2/build/env/bin/python}
"$PYTHON" tools/landing.py
node tools/assemble.mjs
"$PYTHON" tools/placement.py >build/placement.log
"$PYTHON" tools/check_rear.py >build/rear.log
node tools/bundle.mjs
KEYS=Entrance,Center,Forecourt node tools/test.mjs shots
node tools/bundle.mjs --refresh
node tools/fit.mjs >build/fit.log
if [[ ! -f audit/baseline.json ]]; then node tools/compare-views.mjs before >build/before.log; fi
node tools/compare-views.mjs >build/compare.log
node tools/comparison.mjs
export KEYS=Campus,Entrance,Center,Forecourt,LinkB
node tools/test.mjs
node tools/test.mjs mobile
"$PYTHON" tools/route.py
node tools/verify.mjs
