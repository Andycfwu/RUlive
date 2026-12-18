#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work previews
export PATH="$PWD/../../../phase-2/build/env/bin:$PATH"
export PYTHONDONTWRITEBYTECODE=1
{
 python src/wider.py
 python src/context.py
 python src/build.py --block
 python src/build.py
 node src/validate.cjs
 python src/check.py
 python src/junction.py
 python src/register.py
} | tee checks.txt
node src/views.mjs --block | tee block.txt
node src/views.mjs | tee browser.txt
python src/review.py
node src/test-review.mjs | tee -a browser.txt
shasum -a 256 -c SHA256SUMS > verification.txt
