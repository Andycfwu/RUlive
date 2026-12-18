"""Original coursed sandstone with softly worn joints."""

import numpy as np
from PIL import Image

rng = np.random.default_rng(4177)
y, x = np.indices((512, 1024))


def noise(w, h):
    return np.array(
        Image.fromarray(rng.normal(size=(h, w)).astype("f")).resize((1024, 512))
    )


r = y // 64
u = (x + (r % 2) * 96) % 1024
panel = rng.normal(size=(8, 5))[r, u * 5 // 1024]
j = np.minimum(
    np.minimum(y % 64, 63 - y % 64),
    np.minimum((u * 5 % 1024) / 5, (1024 - u * 5 % 1024) / 5),
)
grit = noise(1024, 512)
cloud = noise(60, 55) * 2 + noise(128, 80) * 2 + noise(23, 30) * 3
tone = cloud + grit * 4 + panel * 8 - 23 * np.clip(1 - j / 1.6, 0, 1)
h = np.clip(j / 2, 0, 1) * 0.42 + grit * 0.026 + cloud * 0.01


def save(n, a):
    Image.fromarray(np.uint8(np.clip(a, 0, 255))).save(
        "src/maps/stone_" + n, quality=92
    )


save("base.jpg", tone[:, :, None] + [173, 112, 88])
save("mr.png", np.stack([0 * j, 189 + cloud + grit * 4, 0 * j], 2))
save(
    "normal.png",
    np.stack(
        [
            128 + 64 * (np.roll(h, 1, 1) - np.roll(h, -1, 1)),
            128 - 64 * (np.roll(h, 1, 0) - np.roll(h, -1, 0)),
            254 + 0 * j,
        ],
        2,
    ),
)
