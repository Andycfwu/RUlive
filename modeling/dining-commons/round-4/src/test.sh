set -euo pipefail
node src/baseline.cjs >baseline.txt
node src/validate.cjs model.glb bridge/model.glb
python src/check.py >check.txt
python src/preserve.py >preserve.txt
python src/contact.py >contact.txt
python src/fit.py >fit.txt
python src/delta.py >delta.txt
python src/exposure.py >exposure.txt
python src/patches.py
python src/draw.py
python src/ends.py
python src/trace.py
python ../../round-6/follow-up/check.py 4176 model.glb >overlaps.json
python ../../round-6/follow-up/check.py bridge bridge/model.glb >bridge/overlaps.json
shasum -a 256 model.glb bridge/model.glb >exports.sha256
python src/strip.py >bridge/grid.txt
