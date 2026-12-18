#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews
export PATH="$PWD/../../../phase-2/build/env/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/.work"
{
 python src/wider.py
 python src/context.py
 python src/context.py --ties
 python src/build.py --notch
 python src/build.py
 shasum -a 256 model.glb > .work/digest
 python src/build.py
 shasum -a 256 -c .work/digest
 node src/validate.cjs
 python src/check.py
 python src/junction.py
 python src/register.py
 python src/returns.py
 python ../../round-6/follow-up/check.py 4145 model.glb > overlaps.json
} | tee checks.txt
