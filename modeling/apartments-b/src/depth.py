"""Compare two depth buffers through their final RGB at the same viewpoints."""

import numpy as np
from PIL import Image
from scipy import ndimage

from site_b import WORK

for name in ["Door", "Shops", "Threshold", "Raking", "Corner", "Street"]:
    captures = [
        np.asarray(Image.open(WORK / f"depth-{name}-{near}.png").convert("RGB"), dtype=np.int16)
        for near in [0.16, 0.32]
    ]
    change = np.max(np.abs(captures[0] - captures[1]), axis=2)
    mask = change > 32
    labels, n = ndimage.label(mask, np.ones((3, 3)))
    largest = np.bincount(labels.ravel())[1:].max(initial=0)
    print(
        name,
        int(mask.sum()),
        "of",
        change.size,
        "pixels differ by >32 in at least one channel. Largest component",
        int(largest),
    )
