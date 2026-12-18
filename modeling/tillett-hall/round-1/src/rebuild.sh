set -eu
cd "$(dirname "$0")/.."
mkdir -p .work previews studies
export MPLCONFIGDIR="$PWD/.work/mpl" PYTHONDONTWRITEBYTECODE=1
P=../../../phase-2/build/env/bin/python
"$P" src/identity.py
"$P" src/survey.py
"$P" src/plan.py block
"$P" src/sections.py
"$P" src/model.py
"$P" src/study.py
"$P" src/check.py
node src/validate.cjs
node src/render.cjs block
node src/render.cjs
node src/test.cjs
