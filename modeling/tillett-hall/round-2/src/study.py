"""Alternative volumes and local prototypes. None are master inputs."""

from mesh import *

# Bounds of the outside class 6 strip follow F019 rather than the tile axes.
controls = []


def control(tag, role, a, h, basis, frame="site"):
    x, y = en(a) if frame == "site" else ("", "")
    controls.append([tag, role, frame, *np.round(a, 4), x, y, h, basis])


for x in (1.57, 14.58):
    control(
        "Cap",
        "post foot",
        [x, -1.19],
        36.21,
        "low / trial buried toe under local class 2 estimate",
    )
    control("Cap", "post head", [x, -1.19], 39.91, "low / trial soffit")
for name in ("Canopy", "Loading", "Enclosed"):
    z = Mesh()
    w = Face(z, name, *p[19:21])
    w.bar("Study", -3, 30.45, 40.04, 40.267, -0.03, 5.48)
    if name == "Enclosed":
        w.bar("Brick", -3, 30.45, 34.8, 40.04, 0.0, 5.4)
    else:
        for d in [0, 8, 16, 24, 29.9]:
            w.bar("Frame", d - 0.15, d + 0.15, 35.13, 40.04, 4.83, 5.16)
            control(name, "support", w.pt(d, 5), 35.13, "low / below grade trial")
        if name == "Loading":
            w.bar("Panel", -0.3, 30, 35.13, 36.48, 0, 4.78)
            control(
                name,
                "loading platform",
                w.pt(16, 4.78),
                36.48,
                "low / grade change hypothesis",
            )
    z.write("studies/" + name + ".glb", "Study_" + name)
# Kiosk-sized samples use an arbitrary local origin near 4146. Never place by merge.
for name in ["Door", "Sign"]:
    z = Mesh()
    w = Face(z, name, [0, 0], [1, 0])
    b = 36.43
    w.bar("Landing", -5, 5, b - 0.17, b, -0.5, 4.6)
    if name == "Door":
        for l, r in [(-5, -1.95), (0.96, 5)]:
            w.bar("Brick", l, r, b, 39.91, -0.32, 0)
        w.bar("Brick", -1.95, 0.96, 39.32, 39.91, -0.32, 0)
        w.pane("Glass", -1.95, 0.96, b, 39.32, -0.14)
        for x in [-1.95, -1, -0.916, -0.047, 0.01, 0.85]:
            w.bar("Frame", x, x + 0.065, b, 39.32, -0.15, -0.025)
        for l, r in [(-1.95, -0.98), (-0.91, -0.02), (0.02, 0.91)]:
            for h, hh in [(0, 0.105), (0.90, 1.16), (2.164, 2.237)]:
                w.bar("Coping", l, r, b + h, b + hh, -0.13, -0.02)
        for x in [-0.09, 0.09]:
            w.bar("Rail", x - 0.017, x + 0.017, b + 0.79, b + 1.145, -0.02, 0.065)
        # Gaskets, continuous threshold, pull feet, address numerals.
        for x in [-1.88, -1.02, -0.85, -0.068, 0.075, 0.832]:
            w.bar("Seal", x, x + 0.015, b + 0.105, b + 2.164, -0.142, -0.088)
        for x in [-0.09, 0.09]:
            for h in [0.815, 1.117]:
                w.bar("Rail", x - 0.025, x + 0.025, b + h, b + h + 0.032, -0.12, 0.071)
        w.bar("Frame", -1.94, 0.93, b + 0.003, b + 0.021, -0.20, 0.061)
        w.bar("Rail", 1.04, 1.64, b + 1.61, b + 1.63, 0.029, 0.039)
        w.bar("Coping", 1.04, 1.64, b + 1.65, b + 1.81, 0.028, 0.04)
        w.bar("Coping", 1.45, 1.479, b + 0.95, b + 3.16, 0.003, 0.022)
        w.bar("Frame", 1.03, 1.65, b + 1.15, b + 1.83, 0.002, 0.028)
        w.bar("Seal", 1.38, 1.49, b + 0.82, b + 0.95, 0.002, 0.061)
        w.bar("Soffit", -5, 5, 39.91, 40.13, -0.4, 4.2)
        for x in np.arange(-4.8, 5, 1.2):
            w.bar("Panel", x, x + 0.12, 39.69, 39.91, 0, 4.2)
        for y in [1, 2, 3, 4]:
            w.bar("Panel", -5, 5, 39.7, 39.91, y, y + 0.1)
        w.bar("Precast", 2.3, 2.86, b, 39.91, 2.3, 2.87)
        for tag, x, y in [
            ("sill", 0, -0.02),
            ("left jamb", -0.95, -0.04),
            ("right jamb", 0.92, -0.04),
            ("landing", 0, 1),
            ("support", 2.58, 2.585),
        ]:
            control(
                "Door",
                tag,
                [-x, y],
                b,
                "low / prototype only, no compass tie",
                "unlocated",
            )
    else:
        w.bar("Brick", -4, 1.62, b, 38.56, -0.3, 0)
        for y in range(4):
            w.bar("Precast", -4, 2.06, 38.56 + y * 0.57, 39.115 + y * 0.57, -0.3, 0.195)
        w.bar("Reveal", -4, 2.06, 38.56, 40.83, -0.17, 0.14)
        w.bar("Precast", 1.81, 2.24, b, 40.83, -0.51, 0.04)
        for y in [0.51, 0.68, 1.68, 2.08, 3.27]:
            w.bar("Rail", 1.748, 1.792, b + 0.02, b + 0.975, y, y + 0.044)
        w.bar("Seal", 1.63, 1.67, b + 2.14, 40.82, 0.196, 0.208)
        for y in [0.31, 1.9, 3.5]:
            w.bar("Rail", 1.74, 1.8, b, b + 0.97, y, y + 0.065)
        w.bar("Rail", 1.72, 1.82, b + 0.97, b + 1.03, 0.27, 3.64)
        # Simple original strokes for the visible 2018 lettering.
        w.name = "Letters"
        glyphs = {
            "T": [(0, 6, 5, 7), (2, 0, 3, 6)],
            "I": [(0, 0, 1, 7)],
            "L": [(0, 0, 1, 7), (1, 0, 4, 1)],
            "E": [(0, 0, 1, 7), (1, 0, 4, 1), (1, 3, 4, 4), (1, 6, 4, 7)],
        }
        x = 0.15
        for letter in "TILLETT":
            for l, y, r, Y in glyphs[letter]:
                w.bar(
                    "Seal",
                    x - r * 0.026,
                    x - l * 0.026,
                    39.3 + y * 0.026,
                    39.3 + Y * 0.026,
                    0.192,
                    0.221,
                )
            x -= (max(k[2] for k in glyphs[letter]) + 2) * 0.026
    for key, values in z.data.items():
        if key == "Letters":
            continue
        for mat, tri in values.items():
            values[mat] = (np.asarray(tri)[:, ::-1] * [-1, 1, 1]).tolist()
    if name == "Door":
        from revision import word

        word(Face(z, "Door", [0, 0], [1, 0]), -1.09, b + 1.449, 0.031, 0.019)
    z.write("studies/" + name + ".glb", "Study_" + name)
    if name == "Door":
        trial = Mesh()
        wall = Face(trial, "F025", *p[25:27])
        # Set the front skin just outside the reserved ground envelope. Clip
        # sample margins to the 1.65 m deep soffit, keep one trial post.
        for mat, tri in z.data["Door"].items():
            for f in np.asarray(tri):
                if mat == "Precast":
                    continue
                u = np.clip(f[:, 0] + 4.05, 0.04, 8.49)
                d = f[:, 1] - 1.48
                if mat != "Landing":
                    d = np.minimum(d, -0.08)
                if mat == "Landing":
                    d = np.minimum(d, 1.48)
                a = np.column_stack(
                    [
                        wall.a + u[:, None] * wall.t + d[:, None] * wall.n,
                        np.minimum(f[:, 2], 39.908),
                    ]
                )
                if np.linalg.norm(np.cross(a[1] - a[0], a[2] - a[0])) > 1e-6:
                    trial.poly("Trial", mat, a)
        wall.bar("Precast", 6.35, 6.91, 36.43, 39.91, -0.70, -0.14)
        trial.write("studies/Portico.glb", "Study_Portico")
# Trial mapping only, centered at station 4.05 on F025 in a separate alternative.
w = Face(Mesh(), "trial", *p[25:27])
for tag, s, d in [
    ("sill", 4.05, -1.5),
    ("jamb A", 3.10, -1.52),
    ("jamb B", 5.0, -1.52),
    ("landing", 4.05, 1.0),
    ("post", 6.63, -0.42),
]:
    control(
        "F025 hypothetical",
        tag,
        w.pt(s, d),
        36.43,
        "low / near 36.427, far 36.428, no location tie",
    )
w = Face(Mesh(), "Alternative", *p[23:25])
for role, a, d in [
    ("sill", 21.395, -1.81),
    ("jamb A", 20.445, -1.83),
    ("jamb B", 22.345, -1.83),
    ("landing", 21.395, 1),
]:
    control(
        "F023 hypothetical",
        role,
        w.pt(a, d),
        "",
        "unknown / no survey of transition, near 36.021, far 35.275",
    )
w = Face(Mesh(), "F024", *p[24:26])
control(
    "F024",
    "trial pier",
    w.pt(0.565, -0.30),
    36.21,
    "low / near 36.411, toe allowance only",
)
with open("controls.csv", "w") as out:
    wr = csv.writer(out)
    wr.writerow(
        [
            "group",
            "feature",
            "frame",
            "U",
            "V",
            "E",
            "N",
            "test_H",
            "confidence_and_basis",
        ]
    )
    wr.writerows(controls)
