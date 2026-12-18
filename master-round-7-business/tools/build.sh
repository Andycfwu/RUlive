#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p build assets previews
export PYTHONDONTWRITEBYTECODE=1
P=../phase-2/build/env/bin/python
"$P" tools/objects.py
node tools/pack.cjs
"$P" tools/campus.py >build/audit.log
tail -1 build/audit.log
"$P" tools/check.py
export MPLCONFIGDIR="$PWD/build"
"$P" tools/route_plot.py
