"""Applied graphics, recessed framing and fixtures visible in Rutgers IP&O photos."""

from mesh import *


def roundel(w, m, x, z, r, t, d):
    def p(i, a):
        return w.pt(
            x + a * math.cos(i * math.pi / 16), z + a * math.sin(i * math.pi / 16), d
        )

    for i in range(32):
        if t < r:
            face(m, p(i, r), p(i + 1, r), p(i + 1, r - t), p(i, r - t))
        else:
            face(m, p(i, r), p(i + 1, r), p(i, 0))


def graphics(w, tag, mid, z):
    # Approximate the graphic masses without reconstructing illegible copy.
    if tag == "40":
        x = mid - 2.12
        roundel(w, "Ivory", x, z, 0.39, 0.023, -0.26)
        for a, b, r in [(-0.126, 0, 0.132), (0.126, 0, 0.132), (0, 0.11, 0.147)]:
            roundel(w, "Ivory", x + a, z + b, r, r, -0.258 + a * 0.01)
        w.flat("Ivory", x - 0.034, x + 0.034, z - 0.212, z, -0.255)
        w.flat("Ivory", x - 0.212, x + 0.212, z - 0.231, z - 0.205, -0.254)
        x = mid - 0.934
        face(
            "Leaf",
            w.pt(x, z + 1.842, 0.21),
            w.pt(x + 0.17, z + 1.93, 0.21),
            w.pt(x + 0.23, z + 2.113, 0.21),
            w.pt(x + 0.035, z + 2.01, 0.21),
        )
    elif tag == "80":
        x = mid + 3.655
        roundel(w, "Crimson", x, z, 0.413, 0.03, -0.259)
        roundel(w, "Opal", x, z, 0.383, 0.383, -0.258)
        roundel(w, "Crimson", x, z, 0.343, 0.009, -0.254)
        from letters import label

        label(
            w,
            "HENRY’S",
            "Times New Roman Bold",
            x,
            z + 0.136,
            0.48,
            0.085,
            "Crimson",
            "Crimson",
            -0.251,
            -0.251,
        )
        label(
            w,
            "Diner",
            "Brush Script",
            x,
            z - 0.064,
            0.511,
            0.186,
            "Crimson",
            "Crimson",
            -0.251,
            -0.251,
        )
    elif tag == "10":
        x = mid + 2.08
        roundel(w,"Ivory",x,z+.09,.394,.394,-.247)
        roundel(w,"Copper",x,z+.09,.23,.144,-.242)
        w.flat("Copper",x+.095,x+.26,z-.09,z-.014,-.237)
    elif tag=="50":
        # Red patterned screens behind the two right panes.
        for i in range(2):
            x=mid+1.43+1.475*i
            w.flat("Crimson",x,x+1.27,z-1.33,z+1.06,-.61)
            for y in np.arange(z-1.29,z+1.06,.13):
                w.flat("RedEdge",x,x+1.27,y,y+.031,-.60)
    elif tag == "30":
        from letters import label

        for i, text in enumerate(["kite", "+key"]):
            label(
                w,
                text,
                "Arial Bold",
                mid - 1.113,
                z + 0.06 - i * 0.102,
                0.232,
                0.088,
                "Ivory",
                "Ivory",
                -0.258,
                -0.258,
            )


def backing(w, l, r, z, key, tag):
    # Single reflective pane with perimeter seals. Miter R/E at a narrow corner cap.
    lo = key == "E" and l < 0.01
    hi = key == "R" and r > w.l - 0.01
    x = l + 0.29 if lo else l
    X = r - 0.29 if hi else r
    a = x + 0.63 if lo else x
    b = X - 0.63 if hi else X
    h = z + 0.093
    H = z + 2.776
    m = "Liner" if tag not in ["30", "50"] and key != "E" else "SmokeBack"
    w.flat(m, a, b, h, H, -0.91)
    for u, v in [(x, a), (X, b)]:
        if u == X and hi or u == x and lo:
            continue
        pts = [
            w.pt(u, h, -0.267),
            w.pt(v, h, -0.91),
            w.pt(v, H, -0.91),
            w.pt(u, H, -0.267),
        ]
        face("Reveal", *(pts if u == x else pts[::-1]))
    for t in [h, H]:
        pts = [
            w.pt(x, t, -0.267),
            w.pt(X, t, -0.267),
            w.pt(b, t, -0.91),
            w.pt(a, t, -0.91),
        ]
        face("Cane" if t == h else "Reveal", *(pts if t == h else pts[::-1]))
    w.flat("RetailPane", x, X, h, H, -0.267)
    w.flat("Joint", x + 0.059, x + 0.076, h, H, -0.216)
    w.flat("Joint", X - 0.017, X, h, H, -0.216)
    w.flat("Iron", x, X, H - 0.069, H, -0.252)
    w.flat("Iron", x, X, h, h + 0.032, -0.251)
    w.bar("Silver", x, x + 0.059, z + 0.09, H, -0.082, -0.27)
    if X - x > 0.71:
        w.bar("Cap", a + 0.073, a + 0.116, h, H, -0.717, -0.798)
        w.bar("Reveal", a, b, h + 0.05, h + 0.134, -0.706, -0.901)
        w.bar(
            "Cane" if tag in ["40", "30", "50"] else "Cap",
            a,
            b,
            H - 0.214,
            H - 0.159,
            -0.71,
            -0.879,
        )
        w.flat("Metal", a, b, H - 0.215, H - 0.203, -0.707)


def sill(w, l, r, z):
    # Flat seat under the closed door, then a small tapered concrete nose.
    from contact import grade

    w.bar("Base", l, r, 34.65, z, -0.20, -0.74)

    def points(x):
        u, v, _ = w.pt(x, 0, 0.133)
        return [
            w.pt(x, z, -0.2),
            w.pt(x, grade(u, v)[0] + 0.007, 0.133),
            w.pt(x, 34.65, 0.133),
            w.pt(x, 34.65, -0.2),
        ]

    ll, rr = points(l), points(r)
    face("Base", *ll[::-1])
    face("Base", *rr)
    for i in range(3):
        face("Base", ll[i + 1], rr[i + 1], ll[i])
        face("Base", ll[i], rr[i + 1], rr[i])
