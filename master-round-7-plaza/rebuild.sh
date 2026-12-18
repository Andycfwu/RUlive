#!/bin/sh
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
P="${P:-../phase-2/build/env/bin/python}"
mkdir -p build previews assets
"$P" tools/cloud.py
"$P" tools/ground.py
"$P" tools/props.py
node tools/assemble.cjs
"$P" tools/test.py
"$P" tools/scan.py
"$P" tools/conflicts.py
"$P" tools/viewbuild.py
node tools/bundle.cjs
node tools/review.cjs
node tools/gallery.cjs
