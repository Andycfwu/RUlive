#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews
export TMPDIR="$PWD/.work" PATH="$PWD/../../../phase-2/build/env/bin:$PATH" PYTHONPATH=src:.work/deps PYTHONDONTWRITEBYTECODE=1
if ! python -c 'import mapbox_earcut,imagecodecs,tifffile' 2>/dev/null; then
  python -m venv .work/venv
  .work/venv/bin/python -m pip install --disable-pip-version-check --no-cache-dir --target .work/deps --no-deps mapbox_earcut==2.1.0 tifffile==2024.8.30 imagecodecs==2024.12.30
fi
{
python src/evidence.py
python src/build.py
shasum -a 256 model.glb > SHA256SUMS
node src/replace.cjs RUL_A round-3
python src/overlay.py
python src/fit.py
python src/doorcheck.py
python src/diagram.py
python src/overlap.py ../round-3/model.glb > baseline-overlaps.json
python src/overlap.py > overlaps.json
python src/additional.py | tee audit.txt
node src/views.mjs Before-
node src/views.mjs
python src/gallery.py "Apartments A 4177 · Round 4"
} 2>&1 | tee validation.txt
