#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p build assets previews audit
PYTHON=${PYTHON:-../phase-2/build/env/bin/python}
export PYTHON
"$PYTHON" tools/apron.py
node tools/assemble.mjs
"$PYTHON" tools/check_apron.py
"$PYTHON" tools/placement.py >build/placement.log
"$PYTHON" tools/route.py
"$PYTHON" tools/check_rear.py >build/rear.log
node tools/bundle.mjs
export KEYS=Campus,Entrance,Forecourt,Crossing,Balcony,Bend,LinkB
node tools/test.mjs shots >build/preview.log
node tools/bundle.mjs
node tools/fit.mjs >build/fit.log
if [[ ! -f audit/baseline.json ]]; then node tools/compare-views.mjs before >build/before.log; fi
node tools/compare-views.mjs >build/after.log
node tools/comparison.mjs
node tools/test.mjs >build/desktop.log
node tools/test.mjs mobile >build/mobile.log
node tools/verify.mjs
