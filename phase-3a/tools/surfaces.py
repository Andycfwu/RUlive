"""Original, repeatable PBR maps for Livingston B. Inputs are the Phase 3A observations."""

from pathlib import Path

BRICK = "B_BuffBrick"
COPPER = "B_PatinaCopper"
BASE = 40.53  # modeled clear head of the B walk in NAVD88
TOP = 48.506  # measured roof of the garden wing
COURSE = (TOP - BASE) / 17
# Working pitches, including joint. Unit ratios come from G1. Neither is a shop drawing.
SPECS = {
    BRICK: (0.39, 0.10, 8, 32),
    COPPER: (1.31 * COURSE, COURSE, 24, 15),
}
DIR = Path(__file__).resolve().parents[1] / "textures"


def generate():
    import csv

    import numpy as np
    from PIL import Image
    from scipy.ndimage import zoom

    with (DIR.parent / "materials.csv").open() as stream:
        colors = {
            d["id"]: np.array(list(bytes.fromhex(d["working_sRGB"][1:])), np.float32)
            for d in csv.DictReader(stream)
        }
    DIR.mkdir(exist_ok=True)
    n = 1024
    rng = np.random.default_rng(4178)

    def noise(k):
        grid = rng.standard_normal((k, k * aspect), dtype=np.float32)
        field = zoom(grid, n / k, order=3, mode="grid-wrap", grid_mode=True)
        return (field - field.mean()) / field.std()

    def smooth(d, start, end):
        f = np.clip((d - start) / (end - start), 0, 1)
        return f * f * (3 - 2 * f)

    def rgb(f):
        return f[:, :, None]

    def write(key, role, data):
        a = np.clip(np.rint(data), 0, 255).astype(np.uint8)
        image = Image.fromarray(a)
        if role == "base":
            image.save(DIR / f"{key}_{role}.jpg", subsampling=0, quality=94, optimize=True)
        else:
            image.save(DIR / f"{key}_{role}.png", optimize=True)

    for key, (w, h, nx, ny) in SPECS.items():
        # UV-v increases upwards. Raster rows run downward. The bond must close at both tile edges.
        copper = key == COPPER
        aspect = 2 if copper else 1
        y, x = np.indices((n, n * aspect), dtype=np.float32) + 0.5
        x /= n * aspect
        y /= n
        rows = (1 - y) * ny
        row = np.floor(rows).astype(np.int32)
        shift = (row % 3) / 3 if copper else (row % 2) * 0.25
        cols = x * nx + shift
        col = np.floor(cols).astype(np.int32) % nx
        u, v = (cols % 1).astype(np.float32), rows % 1

        def units(nx=nx, ny=ny, row=row, col=col):
            return np.clip(rng.standard_normal((ny, nx), dtype=np.float32), -2.1, 2.1)[row, col]

        # Distances to real horizontal and vertical seams, in metres.
        dx, dy = w * np.minimum(u, 1 - u), h * np.minimum(v, 1 - v)
        fine = noise(512)
        fleck = rng.standard_normal(x.shape, dtype=np.float32)
        cloud = 0.54 * noise(22) + 0.31 * noise(67) + 0.21 * noise(160)
        tone, hue = units(), units()
        if copper:
            # Matte pre-patina. Adjacent sheets vary in value and blue/green balance.
            # The narrow rolled edges cast a fine line along a three-course stagger.
            d = np.minimum(dx, dy)
            mask = smooth(d, 0.0008, 0.0076)
            roll = np.exp(-(((dy - 0.009) / 0.004) ** 2))
            edge = np.exp(-d / 0.031)
            streak = noise(85) * 0.45 + cloud
            wash = 6.6 * noise(7) + 6.9 * streak + 2.6 * fine + 2.4 * fleck
            level = 14.6 * tone + wash + 2.7 * (u - 0.5) * units() - 8.0 * edge
            color = (
                colors["03"]
                + [0, 2, 5]
                + rgb(level)
                + rgb(hue) * [3.5, 2.7, -1.8]
                + rgb(cloud) * [0.7, 2.3, 0.1]
                + rgb(roll) * 8
            )
            color = color * rgb(0.46 + 0.54 * mask)
            arch = (np.sin(np.pi * u) * np.sin(np.pi * v)) ** 2
            relief = (
                0.0046 * smooth(d, 0.0003, 0.012)
                + 0.0017 * roll
                + 0.0027 * arch * units()
                + 0.00022 * cloud
                + 0.00005 * fine
            )
            rough = 0.55 - tone * 0.022 - 0.022 * streak + 0.06 * edge
        else:
            # A quarter-unit head joint offset can be seen at the upper left of G1.
            # Gently eroded edges, sparse inclusions, flecked face and recessed warm mortar.
            d = np.minimum(dx, dy) + 0.00048 * fine + 0.00028 * fleck
            mask = smooth(d, 0.0038, 0.0063)
            pits = np.maximum(0, -fleck - 1.64)
            grit = 2.1 * cloud + 2.2 * fine + 2.9 * fleck - 37 * pits
            # The palette is display-referred. Compensate for the viewer's warm light
            # and joint coverage before the shader converts the material back to sRGB.
            face = colors["01"] + [17, 21, 28] + rgb(2.9 * tone + grit) + rgb(hue) * [0.4, -0.7, -2.0]
            mortar = colors["02"] + [18, 23, 26] + rgb(2 * cloud + 3 * fleck)
            color = mortar + (face - mortar) * rgb(mask)
            relief = (
                0.0034 * smooth(d, 0.0026, 0.0085) + 0.00014 * cloud + 0.00010 * fine - 0.00026 * pits
            )
            rough = 0.89 - 0.064 * mask + 0.011 * tone + 0.008 * cloud
        # Central differences across periodic boundaries, tangent +Y toward the top of the image.
        sx = (np.roll(relief, 1, 1) - np.roll(relief, -1, 1)) * (aspect * n / (2 * w * nx))
        sy = (np.roll(relief, -1, 0) - np.roll(relief, 1, 0)) * (n / (2 * h * ny))
        N = np.stack((sx, sy, np.ones_like(sx)), axis=2)
        normal = 127.5 + 127.5 * N / np.linalg.norm(N, axis=2, keepdims=True)
        # Quantize only the data channels, retaining fine albedo texture for close views.
        normal[:, :, :2] = 128 + 3 * np.rint((normal[:, :, :2] - 128) / 3)
        data = np.stack(
            (np.full_like(x, 255), np.round(rough * 255 / 4) * 4, np.zeros_like(x)), axis=2
        )
        write(key, "base", color)
        write(key, "normal", normal)
        write(key, "mr", data)
        print(key, "tile (m)", w * nx, h * ny, "mean sRGB", np.mean(color, axis=(0, 1)).round(1))


if __name__ == "__main__":
    generate()
