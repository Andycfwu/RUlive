#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/../../../phase-2/build/env/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 TMPDIR="$PWD/.work"
mkdir -p .work previews
bash src/geometry.sh
python src/details.py | tee details.txt
python src/roof.py | tee roof.txt
bash src/browser.sh
python src/motion.py | tee motion.txt
python src/review.py
node src/test-review.mjs | tee -a browser.txt
shasum -a 256 -c SHA256SUMS > verification.txt
