#!/bin/bash
# Run from modeling/apartments-c/round-4 in the project checkout.
set -euo pipefail
mkdir -p .work previews
export PYTHONDONTWRITEBYTECODE=1 MPLCONFIGDIR="$PWD/.work/mpl" PYTHONPATH=src
if [ ! -x .work/env/bin/python ]; then
  python3 -m venv .work/env
  .work/env/bin/python -m pip install --cache-dir .work/pip -r src/requirements.txt
fi
.work/env/bin/python src/register.py
.work/env/bin/python src/ground.py
.work/env/bin/python src/model.py
shasum -a 256 model.glb >.work/repeat
.work/env/bin/python src/model.py
shasum -a 256 -c .work/repeat
bash src/test.sh
node src/render.cjs
bash src/finish.sh
