"""Flag isolated brightness excursions during small lateral camera movements."""

import json

import numpy as np
from PIL import Image
from scipy.ndimage import label

from site_b import BASE, OUT, WORK

# Fixed pixel bounds on the delivered 1480 x 930 cameras, left/top inclusive.
regions_of_interest = {
    "Raking": ("cinema decal", 316, 348, 472, 475),
    "Metal": ("oblique metal return", 430, 42, 712, 870),
    "Bay": ("central apartment blind", 528, 504, 673, 637),
    "Shops": ("shop signage", 711, 299, 975, 455),
    "Street": ("distant metal edge", 1050, 257, 1175, 410),
}
rows = {}


def image(path):
    with Image.open(path) as im:
        assert im.size == (1480, 930)
        return np.array(im.convert("RGB"), dtype=np.int16)


for name in ["Raking", "Metal", "Bay", "Shops", "Street"]:
    tag, x0, y0, x1, y1 = regions_of_interest[name]
    rows[name] = {"region": tag, "xyxy": [x0, y0, x1, y1]}
    for key in ["old", "new"]:
        previous = None
        direction = None
        events = []
        local = []
        common = None
        for step in range(-2, 3):
            current = image(WORK / f"{key}-{name}-{step}.png")
            if step == 0:
                assert np.array_equal(
                    current,
                    image(OUT / "portable" / f"{name}-{'before' if key == 'old' else 'after'}.png"),
                )
            if previous is not None:
                delta = current - previous
                if direction is not None:
                    # Either bright or dark isolated peak in the same channel.
                    mask = (
                        ((direction > 32) & (delta < -32)) | ((direction < -32) & (delta > 32))
                    ).any(axis=2)
                    events.append(int(mask.sum()))
                    local.append(int(mask[y0:y1, x0:x1].sum()))
                    common = mask if common is None else common & mask
                direction = delta
            previous = current
        regions, _ = label(common, np.ones((3, 3)))
        rows[name][key] = {
            "isolated_peaks": events,
            "region_peaks": local,
            "region_repeat": int(common[y0:y1, x0:x1].sum()),
            "repeat_pixels": int(common.sum()),
            "largest_patch": int(np.bincount(regions.ravel())[1:].max(initial=0)),
        }
    print(name, rows[name])
(BASE / "motion.json").write_text(json.dumps(rows, indent=2) + "\n")
