#!/bin/bash
set -euo pipefail
mkdir -p previews
export PYTHONDONTWRITEBYTECODE=1
{
  python src/build.py
  node src/validate.cjs
  python src/overlay.py
  python src/fit.py
  python src/doorcheck.py
  python src/diagram.py
} | tee checks.txt
