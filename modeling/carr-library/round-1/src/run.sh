#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews
export TMPDIR="$PWD/.work" PATH="$PWD/../../../phase-2/build/env/bin:$PATH" PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1
if [ -f .work/cloud.npy ]; then unlink .work/cloud.npy; fi
{
  node -v
  node -p 'const m="../../../master-round-5/node_modules/";["three","playwright-core"].map(n=>n+" "+require(m+n+"/package.json").version)'
  python src/register.py
  python src/form.py
  python src/detail.py
  python src/context.py
  node src/validate.cjs
  python src/check.py
  python src/overlap.py > overlaps.json
  cat overlaps.json
  python -c 'import json; a=json.load(open("overlaps.json")); assert not a["broad_overlaps"] and not a["unmatched"]'
  python src/plates.py
  node src/views.mjs Block-
  node src/views.mjs
  node src/gallery.mjs
  shasum -a 256 model.glb previews/Block.glb previews/FitGround.glb
} 2>&1 | tee validation.txt
if [ -f .work/cloud.npy ]; then unlink .work/cloud.npy; fi
