from mesh import *


def stack(w, left, right, rows, seed, five=False):
    # Opaque panes sit behind a deep folded precast reveal. Keep rib seams open.
    mid = (left + right) * 0.5
    for x in [left, right]:
        if x == left:
            w.bar("Precast", x, x + 0.225, 39.91, 54.37, -0.51, 0.108)
            w.bar("Rim", x + 0.05, x + 0.20, 40.53, 54.37, 0.103, 0.132)
        else:
            w.bar("Precast", x - 0.225, x, 39.91, 54.37, -0.51, 0.108)
            w.bar("Rim", x - 0.20, x - 0.05, 40.53, 54.37, 0.103, 0.132)
    a = left + 0.225
    b = right - 0.225
    for j in range(5 if five else 4):
        z = 40.32 + j * 3.41
        sill = z + 0.49
        head = z + 2.65
        if j not in rows:
            w.pane("Unresolved", a, b, z, z + 3.41, 0)
            continue
        w.bar("Panel", a, b, z, sill, -0.5, -0.018)
        w.bar("Rim", a, b, sill - 0.18, sill + 0.025, -0.46, 0.047)
        w.bar("Precast", a, b, head, z + 3.39, -0.5, -0.023)
        w.pane("Seal", a, b, z + 3.39, z + 3.41, -0.064)
        # dark rectangular underside observed in Rutgers opening sequence
        for t in [-0.19, 0.19]:
            w.bar(
                "Seal",
                mid + t - 0.124,
                mid + t + 0.124,
                head - 0.016,
                head + 0.002,
                -0.353,
                -0.16,
            )
        # Single transparent skin. Close the recess with a dark back, not another pane.
        w.pane("Glass", a, b, sill, head, -0.647)
        for x in (a, b - 0.012):
            w.bar("Reveal", x, x + 0.012, sill, head, -0.65, -0.47)
        for z1 in (sill + 0.025, head - 0.013):
            w.bar("Reveal", a, b, z1, z1 + 0.012, -0.65, -0.47)
        for u in [a, b - 0.067, mid - 0.035]:
            w.bar("Frame", u, u + 0.067, sill + 0.025, head, -0.477, -0.397)
        for h in [sill + 0.025, head - 0.056]:
            w.bar("Frame", a, b, h, h + 0.054, -0.48, -0.389)
        for k, (x, y) in enumerate(
            ((a + 0.067, mid - 0.035), (mid + 0.032, b - 0.067))
        ):
            w.pane("Glazing", x, y, sill + 0.079, head - 0.056, -0.466)
            for u in (x, y - 0.017):
                w.bar("Seal", u, u + 0.017, sill + 0.079, head - 0.056, -0.50, -0.447)
            for z1 in (sill + 0.079, head - 0.075):
                w.bar("Seal", x + 0.017, y - 0.017, z1, z1 + 0.019, -0.49, -0.446)
            lo = sill + [0.1, 0.64, 1.51, 0.28, 1.87, 0.13][(seed + j * 3 + k) % 6]
            w.pane(
                "Shade" if (seed + j + k) % 3 else "Blind",
                x,
                y,
                lo,
                head - 0.056,
                -0.582,
            )
            w.bar("Coping", x, y, lo, lo + 0.023, -0.588, -0.563)
            if (j + seed) % 3 == 1:
                for l in np.arange(x + 0.037, y, 0.087):
                    w.pane("Blind", l, min(l + 0.014, y), lo, head - 0.06, -0.575)
    if not five:w.bar("Precast", a, b, 53.96, 54.364, -0.5, 0)
    w.bar("Panel", a, b, 39.91, 40.32, -0.51, 0)


def add(T, p):
    for i in (25, 26):
        w = Face(T, "Cap" if i == 26 else "Return", *p[i : i + 2])
        if i==25:
            # A03 and V8 independently show a glazed run and a solid end at v26.
            # 1029 resolves seven stacks and five rows on this face only.
            start,stop,count=1.19,19.64,7
            pitch=(stop-start)/count
            w.bar("Panel",0,start,39.91,54.364,-.52,.003)
            for z0,z1 in zip([39.91,40.53,43.73,47.14,50.55,53.96],
                             [40.53,43.73,47.14,50.55,53.96,54.364]):
                w.bar("Panel",stop,w.L,z0,z1-.022,-.52,-.017)
                w.pane("Reveal",stop,w.L,z1-.022,z1,-.052)
                if 41<z1<54:
                    w.bar("Precast",stop+.16,w.L-.31,z0+.2,z1-.39,-.024,.004)
            for x in [stop+.035,w.L-.28]:
                w.bar("Precast",x,x+.19,39.91,54.364,-.033,.085)
        else:
            start=.28
            count=5
            pitch=(np.linalg.norm(p[0]-p[26])-2*start)/count
            w.bar("Precast",0,start,39.91,54.364,-.52,.003)
            w.bar("Precast",w.L-start,w.L,39.91,54.364,-.52,.003)
        for j in range(count):
            x=start+j*pitch
            # Each face has an independent count.
            if i==26:
                from tower import bay
                bay(w,x,x+pitch,4-j)
            else:
                # Retain the verified rib/reveal profile. Remap the vertical module only.
                z=Mesh()
                sample=Face(z,'Return',*p[25:27])
                stack(sample,x+.016,x+pitch-.016,range(5),j,True)
                for mat,tri in z.data['Return'].items():
                    a=np.array(tri)
                    h=a[:,:,2]
                    rib=np.isclose(h,54.37,atol=.00001)
                    h[:]=np.where(h<40.32,h,40.32+(h-40.32)*.8)
                    h[rib]=54.37
                    T.data['Return'][mat].extend(a.tolist())
                w.bar("Precast",x+.241,x+pitch-.241,53.96,54.364,-.5,0)
            for a in (x,x+pitch-.016):
                w.pane("Seal",a,a+.016,39.91,54.364,-.05)
        for j in np.arange(0.05, w.L, 0.92):
            w.bar("Coping", j, j + 0.02, 54.55, 54.607, -0.18, 0.035)
    # A removable trial support line inside the footprint. No assumed door axis.
    for x in [1.57, 14.58]:
        T.solid(
            "TrialPosts",
            "Precast",
            sh.box(x - 0.275, -1.47, x + 0.275, -0.91),
            36.21,
            39.91,
        )
        T.solid(
            "TrialPosts", "Rim", sh.box(x - 0.34, -1.54, x + 0.34, -0.84), 39.69, 39.91
        )
    from fronts import core
    T.sides("CapInfill","OchreBrick",core,34.82,39.91)
    # Retain the existing N1 and N2 feet and the exit between piers.
    for x in (4.66,7.77,10.90):
        T.solid("WalkPosts","Precast",sh.box(x-.256,-1.445,x+.256,-.935),36.21,39.91)
    # Return edges and fascia only in the unconfirmed portico zone
    for i in [23, 0]:
        w = Face(T, "Edges", *p[i : i + 2])
        w.bar("Soffit", 0, w.L, 39.89, 39.91, -0.23, 0.032)
        w.bar("Coping", 0, w.L, 40.50, 40.525, -0.02, 0.051)
    # Separate low relief on nested rooftop surfaces.
    for x, y, X, Y, z in [
        (49.05, -29.42, 61.48, -17.3, 45.958),
        (12.43, -46.63, 24.05, -34.81, 47.425),
        (4.57, -12.38, 11.95, -6.58, 58.944),
        (4.76, -22.52, 11.2, -15.85, 58.674),
    ]:
        rect = sh.box(x, y, X, Y)
        T.solid(
            "Trim",
            "Coping",
            rect.buffer(0.05, join_style=2) - rect.buffer(-0.1, join_style=2),
            z - 0.12,
            z + 0.032,
        )
    # Paired circular forms in 2025 aerial. No mechanical specification inferred.
    for x in [6.57, 9.97]:
        o = sh.Point(x, -9.7)
        T.solid("Circular", "Louver", o.buffer(1.39, quad_segs=16), 58.944, 58.968)
        T.solid("Circular", "Rim", o.buffer(1.49) - o.buffer(1.37), 58.944, 59.024)
        T.solid("Circular", "Coping", o.buffer(0.24), 58.966, 59.015)
        for j in range(8):
            a = j * np.pi / 4
            t = np.array([np.cos(a), np.sin(a)])
            n = np.array([-t[1], t[0]])
            T.solid(
                "Circular",
                "Plant",
                sh.Polygon(
                    [
                        [x, -9.7] + t * l + n * r
                        for l, r in [
                            (0.23, 0),
                            (0.24, 0.075),
                            (1.36, 0.11),
                            (1.36, 0.02),
                        ]
                    ]
                ),
                58.969,
                58.993,
            )
