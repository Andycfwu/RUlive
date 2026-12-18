"""Blind pattern and wood veneer generated at physical scale."""

from PIL import Image
import numpy as np


def generate():
    t = np.arange(512)[:, None] % 16
    shade = np.repeat(
        np.uint8(255 - np.where(t < 2, 62, 18 * (16 - t) / 16)), 16, axis=1
    )
    Image.fromarray(shade).save("src/maps/blind.png")
    r = np.random.default_rng(4177)

    def noise(w, h):
        return np.asarray(
            Image.fromarray(r.normal(size=(h, w)).astype("f")).resize((512, 1024))
        )

    grain = 9 * noise(340, 9) + 4 * noise(46, 4) + 3 * noise(512, 900)
    Image.fromarray(np.uint8(np.clip(grain[:, :, None] + [143, 93, 69], 0, 255))).save(
        "src/maps/wood.jpg", quality=92
    )


if __name__ == "__main__":
    generate()
