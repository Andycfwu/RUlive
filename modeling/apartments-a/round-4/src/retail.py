"""Shop glazing, threshold fit and continuous folded sunshade on the street axes."""

from mesh import *
from bays import bays, report
from letters import nameplate
from field import qsign
from shop_detail import graphics, backing, sill
from contact import grade, extrema

schedules = {}


def trim(w, m, x, X, z, Z, d, b, t):
    for l, r, h, H in [
        (x, x + t, z, Z),
        (X - t, X, z, Z),
        (x + t, X - t, z, z + t),
        (x + t, X - t, Z - t, Z),
    ]:
        w.flat(m, l, r, h, H, d)
    w.jamb(m, x + t, X - t, z + t, Z - t, d, b)


def tube(x, y, r, z, Z, m, n=20):
    ps = [
        (x + r * math.cos(a), y + r * math.sin(a))
        for a in np.arange(n) * 2 * math.pi / n
    ]
    for p, q in zip(ps, ps[1:] + ps[:1]):
        face(m, (*p, z), (*q, z), (*q, Z), (*p, Z))


def post(w, u,off=.37):
    x, y, _ = w.pt(u, 0, off)
    h = grade(x, y)[0]
    print("post",round(float(x),3),round(float(y),3),round(float(h),3))
    tube(x, y, 0.307, h+.038, 39.725 if off==.37 else 39.03, "Silver", 24)
    tube(x, y, 0.312, h + 0.018, h + 0.047, "Cap", 24)
    tube(x, y, 0.31, 37.803, 37.82, "Cap", 24)
    if off==.37:w.bar("Silver", u - 0.33, u + 0.33, 39.72, 39.847, 0.709, -0.35)
    else:disk("Silver",x,y,.329,39.026,39.119,24)
    # flush silver shoe with a thin recessed dark joint
    tube(x, y, 0.319, 34.65, h + 0.025, "Silver", 24)


def shade(w, key):
    # Diagonal corner joint on the N/R inside elbow. At the end the glass turns
    # around the 1004 corner with a diagonal joint.
    l = w.l

    def section(m, d, D, z, Z):
        def pt(end, t, h):
            u = (
                (l - t if key == "N" else l+t if key=="R" else l)
                if end
                else (t + 0.007 if key == "R" else -t+.035 if key=="E" else 0)
            )
            return w.pt(u, h, t)

        q = [pt(i, t, z) for i, t in [(0, D), (1, D), (1, d), (0, d)]]
        r = [p + [0, 0, Z - z] for p in q]
        face(m, *r)
        face(m, *q[::-1])
        for i in range(4):
            face(m, q[i - 1], q[i], r[i], r[i - 1])

    section("Bronze", 0.0, 0.195, 38.89, 39.27)
    section("Silver", 1.84, 1.98, 38.956, 39.163)
    section("Cap", 1.862, 1.973, 38.935, 38.956)
    for i in range(10):
        section("Silver", 0.205 + i * 0.165, 0.320 + i * 0.165, 39.04, 39.11)
    a, b = (2.1 if key == "R" else 0.08), (l - 2.03 if key == "N" else l - 0.12)
    for j, x in enumerate(np.linspace(a, b, round((b - a) / 1.32) + 1)):
        w.bar("Silver", x - 0.027, x + 0.027, 38.948, 39.04, 1.86, 0.17)
        w.bar("Silver", x - 0.030, x + 0.030, 38.90, 39.01, 0.375, 0.09)
        if (
            j % 3 == 1
            and x + 0.46 < b
            and all(
                abs(station - x - 0.339) > 0.43
                for _, _, station, _, _, _, col in bays(key, l)
                if col
            )
        ):
            w.bar("Iron", x + 0.318, x + 0.36, 38.872, 38.96, 0.32, 0.084)
            u, v, _ = w.pt(x + 0.339, 0, 0.277)
            tube(u, v, 0.101, 38.78, 38.902, "Cap", 12)
            disk("Cream", u, v, 0.079, 38.784, 38.8, 10)


def door(w, l, r, z, key):
    # The dark reveal turns from the facade onto each leaf. Only a single
    # translucent pane faces the shadow liner. The liner stops behind the reveal.
    count = 1 if key == "single" else 2
    metal = key == "80"
    trim(w, "Silver", l, r, z, z + 2.526, -0.147, -0.34, 0.064)
    for j in range(count):
        a = l + 0.067 + (r - l - 0.134) * j / count
        b = a + (r - l - 0.134) / count - 0.005
        w.flat("Liner", a, b, z, z + 2.46, -0.72)
        # Do not put a second sill surface over the threshold.
        for i,k,h,H in [(b,b,z,z+2.46),(b,a,z+2.46,z+2.46),(a,a,z+2.46,z)]:
            face("Joint",w.pt(i,h,-.35),w.pt(k,H,-.35),w.pt(k,H,-.72),w.pt(i,h,-.72))
        t = 0.098 if metal else 0.155
        h = z + 0.032
        H = z + 2.454
        m = "Silver" if metal else "Iron" if key=="10" else "Wood"
        # Wood faces are set back behind a light metal perimeter.
        for x, X, s, S in [
            (a, a + t, h, H),
            (b - t, b, h, H),
            (a + t, b - t, h, h + 0.315),
            (a + t, b - t, H - 0.193, H),
        ]:
            w.flat(m, x, X, s, S, -0.34)
        if metal:w.bar("Silver",a+t,b-t,z+1.026,z+1.098,-.323,-.39)
        trim(w, "Iron", a + t, b - t, h + 0.315, H - 0.193, -0.325, -0.39, 0.032)
        w.flat("DoorPane", a + t + 0.032, b - t - 0.032, h + 0.347, H - 0.225, -0.39)
        w.bar("Silver", a + 0.02, b - 0.02, z + 1.006, z + 1.081, -0.455, -0.511)
        u = b - 0.071 if j == 0 else a + 0.071
        w.bar("Cap", u - 0.032, u + 0.032, z + 0.89, z + 1.19, -0.318, -0.349)
        w.bar(
            "Silver",
            u - 0.114 if not j else u - 0.013,
            u + 0.013 if not j else u + 0.114,
            z + 1.035,
            z + 1.069,
            -0.245,
            -0.317,
        )
        w.bar("Iron", a, b, z + 0.012, h, -0.335, -0.37)
        from shop_detail import roundel

        roundel(w, "Silver", u, z + 1.127, 0.024, 0.024, -0.316)
        roundel(w, "Iron", u, z + 1.127, 0.014, 0.014, -0.315)
        hinge = a if j == 0 else b - 0.02
        for t in [0.23, 1.38, 2.16]:
            w.bar("Cap", hinge, hinge + 0.02, z + t, z + t + 0.121, -0.314, -0.352)
    w.bar("Silver", l, r, z + 2.526, z + 2.561, -0.14, -0.35)
    w.flat("ShopSmoke", l, r, z + 2.561, z + 2.776, -0.246)
    sill(w, l, r, z)
    w.bar("Silver", l + 0.043, r - 0.043, z, z + 0.012, -0.20, -0.367)
    if key != "single":
        nameplate(w, key, (l + r) / 2, z)
        graphics(w, key, (l + r) / 2, z + 1.51)


def height(w, l, r):
    p = Polygon(
        [w.pt(u, 0, d)[:2] for u, d in [(l, -0.39), (r, -0.39), (r, 0.18), (l, 0.18)]]
    )
    return round(float(max(extrema(p))[0]) + 0.011, 4)


def run(w, key):
    group("Retail_" + key)
    heights = {}
    schedules[key] = (w, heights)
    for bay, a, b, cells, tag, source, col in bays(key, w.l):
        if col:
            post(w, b)
        for code, l, r in cells:
            if code == "P":
                w.flat("Stone", l, r, 34.35, 39.85)
                continue
            z = height(w, l, r) if code in "DS" else 35.11
            if code in "DS":
                heights[tag] = z
                door(w, l, r, z, tag)
            else:
                # Lower glass, deep shadow box, separate inner rail and return.
                # Support each pane on a continuous low shoe.
                w.flat("Base", l, r, 34.43, z, -0.082)
                w.bar("Silver", l, r, z - 0.018, z + 0.091, -0.052, -0.30)
                backing(w, l, r, z, key, tag)
            if key == "R" and r > w.l - 0.01:
                r -= 0.29
            if key == "E" and l < 0.01:
                l += 0.29
            w.bar("Silver", l, r, z + 2.759, z + 2.816, -0.064, -0.271)
            if code in "DS":
                w.flat("ShopSmoke", l, r, z + 2.82, 38.922, -0.254)
            else:
                w.flat("SmokeBack", l, r, z + 2.82, 38.922, -0.584)
                w.jamb("Reveal", l, r, z + 2.82, 38.922, -0.254, -0.584)
                w.flat("RetailPane", l, r, z + 2.82, 38.922, -0.254)
                for t in [38.58, 38.66, 38.74]:
                    w.flat("Cap", l, r, t, t + 0.036, -0.468)
            w.bar("Iron", l, r, 38.861, 38.922, -0.078, -0.266)
            w.bar("Silver", l, l + 0.056, z + 2.82, 38.91, -0.08, -0.266)
            w.flat("Frit", l, r, 38.922, 39.76, -0.25)
            w.bar("Silver", l, l + 0.058, 38.92, 39.76, -0.075, -0.255)
            w.bar("Bronze", l, r, 39.76, 39.845, 0.043, -0.275)
    for u in [0, w.l - 0.084]:
        if key == "R" and u > 0 or key == "E" and u == 0:
            x = 0 if key == "E" else w.l - 0.315
            w.bar("Silver", x, x + 0.315, 34.6, 39.837 if key=="R" else 39.839, 0.014, -0.27)
            w.bar("Bronze", x, x + 0.315, 39.761, 39.843 if key=="R" else 39.841, 0.042, -0.272)
        else:
            w.bar("Silver", u-.004 if key=="R" else u, u + 0.084, 34.60, 39.85, 0.008, -0.92)
    if key=="N":post(w,.49)
    if key=="E":
        # Freestanding return posts under the slatted shade and a second channel sign.
        post(w,-1.04,1.11)
        post(w,w.l-.38,1.11)
        for h in [38.07,38.42]:w.bar("Iron",.42,6.28,h,h+.06,.084,-.012)
        for s in [1.24,3.25,5.35]:w.bar("Iron",s,s+.04,38.12,38.95,.059,.002)
        qsign(w,3.42,38.30)
        # Corner post fixture housing in 1004.
        x,y,_=w.pt(-1.04,0,1.55)
        w.bar("Metal",-1.08,-1,38.36,38.45,1.59,1.39)
        disk("Silver",x,y,.127,38.25,38.4,16)
        disk("Iron",x,y,.097,38.169,38.25,16)
    shade(w, key)


def retail(sw, ne):
    # Merge GIS collinear fragments only at the shop level. All upper vertices stay put.
    def edge(p):
        return list(sh.geometry.polygon.orient(p).exterior.coords)

    s = edge(sw)
    n = edge(ne)
    assert s[0][1] < -142 and n[2][1] < -65
    for key, w in [
        ("S", Wall(s[0], s[1])),
        ("N", Wall(n[4], n[6])),
        ("R", Wall(n[6], n[7])),
        ("E", Wall(n[7], n[8])),
    ]:
        run(w, key)
    # Warm stone piers bookend the passages.
    group("RetailPiers")
    for w in [Wall(s[1], s[2]), Wall(n[3], n[4])]:
        w.flat("Stone", 0, w.l, 34.35, 39.85)
    report(schedules)
