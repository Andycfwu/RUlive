"""Review the matched captures, and chart the extent of the photographic evidence."""

import json
from pathlib import Path

import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[1]
views = R / "previews"
work = R / ".work"


def pixels(p):
    with Image.open(p) as im:
        assert im.size == (1480, 930)
        return np.array(im.convert("RGB"), dtype=np.int16)


def difference(a, b):
    d = np.abs(a - b).max(2)
    return dict(
        maximum=int(d.max()),
        over_8=int((d > 8).sum()),
        over_24=int((d > 24).sum()),
        mean=float(d.mean()),
    )


out = {}
for name in json.loads((views / "cameras.json").read_text()):
    a, b = [pixels(views / (name + "-" + s + ".png")) for s in ("before", "after")]
    row = {"change": difference(a, b)}
    if name in ("Axis", "Parking", "Service", "Stack", "End", "CourtStack", "Shade"):
        for j in ["depth", "left", "right"]:
            row[j] = difference(b, pixels(work / (name + "-" + j + ".png")))
    out[name] = row
(views / "comparisons.json").write_text(json.dumps(out, indent=2) + "\n")
