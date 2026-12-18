#!/bin/bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$PWD/.work/mpl" PYTHONPATH=src
for step in audit preserve contact rhythm overlap overlay; do .work/env/bin/python src/$step.py >.work/$step; done
node src/host.cjs RUL_C
node src/validate.cjs >.work/validator
node -e 'const q=require("./validator.json").issues; if(q.numErrors||q.numWarnings)process.exit(1)'
shasum -a 256 -c baseline.sha256 >.work/base
