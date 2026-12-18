"""Check the displayed wall colors and layer switch in the offline viewer captures."""

import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

root = Path(__file__).resolve().parents[1]
with (root / "photo-samples.csv").open() as f:
    photos = list(csv.DictReader(f))


def capture(name):
    with Image.open(root / "build" / ("web-" + name + ".png")) as im:
        return np.asarray(im.convert("RGB"))


def hex3(v):
    return "#{:02X}{:02X}{:02X}".format(*tuple(np.rint(v).astype(int)))


report = {}
for prefix in ("B-", "portrait-"):
    a, b = (capture(prefix + key).astype(float) for key in ("Corner", "plain"))
    # Keep controls and navigation out of the comparison.
    delta = abs(a[95:-125, 30:-80] - b[95:-125, 30:-80]).mean(axis=2)
    changed = float((delta > 12).mean())
    assert changed > 0.07
    report[prefix + "toggle_fraction"] = round(changed, 3)

    # Same camera, same daylight and no controls in the test region.
    for label, on, off in [
        ("corner", "Corner", "no-reflections"),
        ("windows", "Brick", "windows-off"),
        *([("orbit", "orbit", "orbit-off")] if prefix == "B-" else []),
    ]:
        lit, plain = (capture(prefix + k).astype(float) for k in [on, off])
        diff = np.abs(lit - plain)[95:-125, 30:-80].mean(axis=2)
        fraction = float((diff > 8).mean())
        assert 0.025 < fraction < 0.93, (prefix, label, fraction)
        report[prefix + label + "_reflection_fraction"] = round(fraction, 3)


# Check that the actual reflected component changes when the camera orbits,
# using pixels on glass in both shots. Also guard against tinting the brick.
def reflection(name, off):
    return (capture("B-" + name).astype(float) - capture("B-" + off).astype(float))[100:748, 40:1320]


straight = reflection("Brick", "windows-off")
rotated = reflection("orbit", "orbit-off")
both = (abs(straight).mean(2) > 5) & (abs(rotated).mean(2) > 5)
assert both.mean() > 0.04
change = float(abs(straight[both] - rotated[both]).mean())
assert change > 1
report["orbit_reflection_mean_change"] = round(change, 2)
assert abs(straight[280:386, 940:1040]).max() < 2


for shot, material, targets, boxes in [
    ("Brick", "brick", [0, 1, 2, 3], [(995, 123, 1110, 700), (70, 471, 224, 523)]),
    ("Patina", "copper", [5, 6, 7], [(832, 262, 946, 535), (368, 229, 736, 254)]),
]:
    im = capture("B-" + shot)
    assert im.shape == (900, 1440, 3)
    ref = [photos[i]["median_rgb"] for i in targets]
    centers = np.array([list(bytes.fromhex(k[1:])) for k in ref])
    samples = []
    for x0, y0, x1, y1 in boxes:
        region = im[y0:y1, x0:x1].reshape(-1, 3)
        rgb = np.percentile(region, [10, 50, 90], axis=0)
        # This is a regression guard in a fixed lighting setup. It cannot recover reflectance.
        assert np.max(abs(rgb[1] - np.median(centers, axis=0))) < 18
        assert np.ptp(rgb, axis=0).mean() > 10
        samples.append(
            {
                "box": [x0, y0, x1, y1],
                "p10": hex3(rgb[0]),
                "median": hex3(rgb[1]),
                "p90": hex3(rgb[2]),
            }
        )
    report[material] = {"camera": shot, "daylight_photo_medians": ref, "screen_regions": samples}
print(report)
(root / "assets" / "browser-checks.json").write_text(json.dumps(report, indent=2) + "\n")
