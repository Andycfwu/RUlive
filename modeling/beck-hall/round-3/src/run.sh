#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews
export TMPDIR="$PWD/.work" PATH="$PWD/../../../phase-2/build/env/bin:$PATH" PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1
{
python src/evidence.py round-2
python src/build.py
node src/replace.cjs RUL_BECK round-2
python src/overlap.py > overlaps.json
cat overlaps.json
python src/junction.py
python src/roof.py
python src/fit.py | tee registration.txt
python src/check.py | tee geometry.txt
node src/views.mjs Before-
node src/views.mjs
python src/gallery.py "Beck Hall 4145 · Round 3"
} 2>&1 | tee validation.txt
