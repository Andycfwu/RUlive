"""Clock and bridge specific curtain sections. Dusk light informs geometry only."""

from mesh import *


def lights(w, x, X, z, Z, n, floors, d, kind):
    step = (X - x) / n
    # A1: no heavy intermediate floor line across the two-storey crown.
    # Stop recesses short of the adjacent face at the high outside corner.
    crown = kind == "crown"
    bridge = kind == "bridge"
    depth = d - (0.92 if bridge else 0.79)
    w.jamb("Metal", x, X, z, Z, 0, d)
    w.jamb("Reveal", x, X, z, Z, d, depth)
    for i in range(n):
        a = x + i * step
        w.flat("BridgePane" if bridge else "TowerPane", a, a + step, z, Z, d)
        w.flat(
            "LanternLight" if crown else "SmokeBack" if bridge else "Blue",
            a,
            a + step,
            z,
            Z,
            depth,
        )
        if i:
            w.bar("Iron", a - 0.04, a + 0.04, z, Z, d + 0.022, d - 0.078)
            w.bar("Silver", a - 0.029, a + 0.029, z, Z, d + 0.123, d + 0.022)
            w.flat("Reveal", a - 0.027, a + 0.027, z, Z, depth + 0.04)
    for a in [x, X - 0.062]:
        w.bar("Silver", a, a + 0.062, z, Z, d + 0.13, d)
    for t in [z, Z - 0.067]:
        w.bar("Silver", x, X, t, t + 0.067, d + 0.116, d - 0.04)
    for j in range(floors):
        t = z + j * (Z - z) / floors
        top = t + (Z - z) / floors
        if j and kind in ("side", "dial"):
            t = 40.62 + j * (H - 40.62) / 6
        if j and not crown:
            w.bar("Frit", x, X, t - 0.26, t + 0.314, d + 0.012, d - 0.13)
            w.bar("Joint", x, X, t - 0.295, t - 0.26, d + 0.047, d - 0.065)
            for b in [t - 0.35, t + 0.314]:
                w.bar("Silver", x, X, b, b + 0.055, d + 0.098, d - 0.02)
            w.bar("Base", x, X, t - 0.18, t + 0.25, d - 0.14, depth)
        if j and crown:
            w.bar("Silver", x, X, t - 0.035, t + 0.035, d + 0.098, d - 0.048)
        if bridge:
            # Lower guard rail reads through glazing, transom on exterior.
            w.bar("Metal", x, X, t + 1.06, t + 1.109, d - 0.31, d - 0.37)
            w.bar("Silver", x, X, top - 0.69, top - 0.641, d + 0.071, d)
            w.flat("Joint", x, X, top - 0.641, top - 0.614, d + 0.014)
            if j:
                w.bar(
                    "Metal", x - 0.065, X + 0.065, t - 0.045, t + 0.058, 0.51, d + 0.095
                )
                w.bar(
                    "Silver", x - 0.063, X + 0.063, t + 0.058, t + 0.085, 0.506, 0.456
                )
                for i in range(1, n):
                    a = x + i * step
                    w.bar(
                        "Cap", a - 0.024, a + 0.024, t - 0.19, t - 0.045, 0.42, d + 0.09
                    )
        elif not crown:
            w.bar("Metal", x, X, t + 0.97, t + 1.013, d - 0.265, d - 0.32)
    w.bar("Metal", x, X, z + 0.067, z + 0.11, d + 0.141, depth + 0.02)
    w.bar("Sand", x, X, Z - 0.128, Z - 0.067, d - 0.012, depth + 0.02)


def pivot(center):
    # Turn concentric metal caps on the axis of the hands.
    for start, end, r, m in [
        (0, 0.154, 0.214, "Hands"),
        (0.155, 0.295, 0.12, "Metal"),
        (0.295, 0.342, 0.106, "Hands"),
        (0.342, 0.361, 0.065, "Silver"),
    ]:

        def point(i, d):
            a = i * math.pi / 12
            return center + [d, r * math.cos(a), r * math.sin(a)]

        for i in range(24):
            face(
                m,
                point(i, start),
                point(i + 1, start),
                point(i + 1, end),
                point(i, end),
            )
            face(m, point(i, end), point(i + 1, end), center + [end, 0, 0])
