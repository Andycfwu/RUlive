from fit import *

for file in ["first/model.glb", "model.glb"]:
    print(file)
    for n, m, t in triangles(file):
        if n != "RUL_C_Upper" or m != "RUL_C_Silver":
            continue
        for h in [41.87, 45.12, 48.37, 51.62, 54.87, 58.12]:
            # projecting sill upper surface
            a = t[(abs(t[:, :, 2] - h - 0.017) < 1e-5).all(1)]
            rear = a[(a[:, :, 1].min(1) > 54.5)]
            east = a[(a[:, :, 0].min(1) > 181) & (a[:, :, 1].min(1) > 10)]
            print(h, len(rear) // 2, len(east) // 2)
            assert len(east) == 30 and len(rear) == (
                46 if file.startswith("first") or h < 48 else 42
            )
