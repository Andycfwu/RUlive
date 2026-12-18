from mesh import *
import sys

draft = "--block" in sys.argv
if not draft:
    from detail import *
v = np.array(A.exterior.coords)
# Close the GIS apron at the wing lines. Keep the two long street edges.
sw = Polygon([*v[15:21], (-129.25, -94.35), (-114.43, -94.35)])
ne = Polygon([*v[:8], (-114.4, -71.7), (-129.60, -71.7)])
volumes = [
    ("Southwest", sw, L, "Brick"),
    ("Return", ne & box(-140, -65.35, -70, 12), H, "Brick"),
    ("Shoulder", ne & box(-140, -72, -70, -65.35), L, "Brick"),
    ("SouthBridge", box(-124.3, -94.35, -119.45, -84.1), L, "Glass"),
    ("NorthBridge", box(-124.3, -74.45, -119.45, -65.35), H, "Glass"),
    ("Lantern", box(-129.1, -84.1, -115.65, -74.45), T, "Blue"),
    (
        "Clock",
        box(-119.2 if draft else -115.65, -84.1, -112.75, -78.15),
        57.45,
        "Stone",
    ),
]
# Split the low shoulder either side of the high bridge.
volumes[2:3] = [
    ("Shoulder" + str(i), p, L, "Brick")
    for i, p in enumerate((volumes[2][1] - volumes[4][1]).geoms)
]
for name, p, h, m in volumes:
    group(name)
    cap(p, h, "Roof")
    cap(p, 39.85, "Ceiling", True)
    for w in walls(p):
        if draft:
            w.flat(m, 0, w.l, 39.85, h)
        else:
            elevation(w, name, h, m)
for name, p, h, m in [
    ("SouthBase", sw & box(-140, -150, -100, -100.2), 35.1, "Glass"),
    ("NorthBase", ne & box(-140, -65.35, -70, 15), 35.08, "Glass"),
    ("Core", volumes[-2][1], 35.63, "Blue"),
    ("Entry", volumes[-1][1], 35.63, "Stone"),
]:
    group(name)
    for w in walls(p):
        if draft:
            w.flat(m, 0, w.l, 34.35, 39.85)
        else:
            base(w, name, h, m)
group("Landing")
cube("Base", -130, -89.8, 34.9, -110, -74.35, 35.63)
for i in range(3):
    cube(
        "Base",
        -110 + i * 0.47,
        -89.8,
        34.9,
        -110 + (i + 1) * 0.47,
        -74.35,
        35.49 - i * 0.15,
    )
for y in [-95.1, -70.95]:
    for x in [-128.7, -115.18]:
        disk("Metal", x, y, 0.33, 34.5, 39.85)
if not draft:
    extras()
write(".work/block.glb" if draft else "model.glb")
