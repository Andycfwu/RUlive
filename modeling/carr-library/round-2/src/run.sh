#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews
export TMPDIR="$PWD/.work" PATH="$PWD/../../../phase-2/build/env/bin:$PATH" PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1
{
python src/evidence.py round-1
python src/detail.py
node src/replace.cjs RUL_CARR round-1
python src/overlap.py > overlaps.json
cat overlaps.json
python src/check.py
python src/sections.py
node src/views.mjs Before-
node src/views.mjs
python src/gallery.py "Carr Library 4147 · Round 2"
} 2>&1 | tee validation.txt
