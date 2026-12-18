#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash src/test.sh
node src/angle.cjs
PYTHONDONTWRITEBYTECODE=1 ../../../../phase-2/build/env/bin/python src/gallery.py
node src/verify.cjs
