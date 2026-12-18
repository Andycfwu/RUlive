"""Dimensions estimated along A's measured street edges. Consecutive entries are
fixed column stations. Each interval lists light widths as ratios, not a repeat pitch.
D = pair, S = single, P = opaque, g = fixed glazing. All distances in metres."""

from site_a import *
from PIL import ImageFont

# Each tuple ends at the next post. Final intervals end at a wall or corner.
runs = {
    "S": [
        (2.60, "P", "", "9929 / assumed far end"),
        (10.45, "ggggg", "", "9929"),
        (18.38, "ggggg", "", "9929"),
        (26.60, "ggggg", "", "9929"),
        (31.25, "ggg", "", "9929"),
        (40.148, "ggnDngg", "80", "0995"),
    ],
    "N": [
        (8.54, "ggnDngg", "50", "0999 / 1001"),
        (16.24, "ggggg", "", "L4"),
        (24.22, "ggggg", "", "L4"),
        (32.10, "ggggg", "", "L4"),
        (35.97, "ggg", "", "L4"),
        (44.85, "ggnDngg", "40", "1005"),
        (52.68, "ggnDngg", "40b", "1002"),
        (57.762, "gSg", "single", "1002"),
    ],
    "R": [
        (0.74, "g", "", "9881"),
        (9.72, "ggnDngg", "30", "1002"),
        (16.18, "gnDng", "20", "9881 / 9867"),
        (25.83, "gggggg", "", "9867"),
        (35.107, "ggnDngg", "10", "1003"),
    ],
    "E": [(7.652, "ggggg", "", "1004")],
}
# Sign strings use the photographed state of the Rutgers gallery. 20 is a schedule key.
names = {
    "80": "HENRY’S Diner",
    "50": "HOJA Asian Fusion",
    "40": "Kilmer’s Market",
    "30": "kite+key",
    "20": "THE WRIGHT CUT",
    "10": "QDOBA MEXICAN EATS",
    "single": "single leaf",
    "40b": "40 pair",
    "": "",
}


def bays(run, length):
    x = 0
    for j, (X, pattern, key, ref) in enumerate(runs[run]):
        last = j == len(runs[run]) - 1
        if last:
            X = length
        fixed = {"D": 1.86, "S": 1.07, "n": 0.39}
        width = ((X - x) - sum(fixed.get(t, 0.0) for t in pattern)) / max(
            1, pattern.count("g") + pattern.count("P")
        )
        cells = []
        u = x
        for code in pattern:
            size = fixed.get(code, width)
            cells.append((code, u, u + size))
            u += size
        assert abs(u - X) < 0.00001
        yield run + str(j + 1).zfill(2), x, X, cells, key, ref, not last and not (run=="N" and j==6)
        x = X


def report(schedules):
    im = Image.new("RGB", (1840, 1260), "#f6f4ef")
    d = ImageDraw.Draw(im)

    def label(x, y, t, size=20, ink="#213347", bold=False):
        font = ImageFont.truetype(
            "/System/Library/Fonts/Supplemental/Arial"
            + (" Bold" if bold else "")
            + ".ttf",
            size,
        )
        d.text((x, y), t, font=font, fill=ink)

    label(52, 34, "4177    /    Plaza storefronts", 40, bold=True)
    label(
        54,
        98,
        "Left to right facing the shops    •    Dimensions in metres    •    Dots show round columns    •    Dark blue shows transoms",
        23,
    )
    label(
        54,
        138,
        "Glazing in blue-grey    /    door leaves in copper    /    solid pier in stone    /    sign positions above doors    /    dates and sources in sources.csv",
    )
    with open("bays.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            "bay,start_m,end_m,end_column,lights_left_to_right_m,sign_or_entry,door_axis_m,door_E,door_N,threshold_NAVD88,outward_u,outward_v,reference,confidence".split(
                ","
            )
        )
        for row, run in enumerate("SNRE"):
            wall, heights = schedules[run]
            y = 257 + row * 238
            label(
                54,
                y - 47,
                dict(
                    S="S    Southwest wing toward the clock",
                    N="N    Northeast wing from clock toward inside corner",
                    R="R    Return from inside corner toward road",
                    E="E    Glazed end turning away from the road corner",
                )[run],
                23,
                bold=True,
            )
            x0 = 62
            scale = 29
            for key, a, b, cells, id_, ref, col in bays(run, wall.l):
                left = x0 + scale * a
                right = x0 + scale * b
                u = ""
                en = ["", ""]
                for code, l, r in cells:
                    X = x0 + scale * l
                    Y = x0 + scale * r
                    d.rectangle(
                        (X, y + 25, Y, y + 132),
                        "#bb8b77" if code == "P" else "#95b7c2",
                        outline="white",
                        width=2,
                    )
                    if code != "P":
                        d.rectangle((X, y + 25, Y, y + 56), "#354859", outline="white")
                    if code in "DS":
                        u = (r + l) / 2
                        en = (wall.pt(u, 0, -0.34)[:2] @ R + O).round(4)
                        d.rectangle((X, y + 66, Y, y + 132), "#a65334", outline="white")
                        if code == "D":
                            d.line(
                                ((X + Y) / 2, y + 66, (X + Y) / 2, y + 132), "white", 2
                            )
                        label(
                            (left + right) / 2 - 4.2 * len(names[id_]),
                            y - 1,
                            names[id_],
                            16,
                            "#973c2b",
                            True,
                        )
                if col:
                    d.ellipse((right - 6, y + 126, right + 6, y + 138), "#182d44")
                label(left + 2 if b - a > 2 else left - 19, y + 146, key, 16, bold=True)
                label(left + 2 if b - a > 2 else left - 20, y + 169, "%.2f" % a, 15)
                w.writerow(
                    [
                        key,
                        round(a, 3),
                        round(b, 3),
                        "yes" if col else "end",
                        " ".join("%s%.3f" % (t, r - l) for t, l, r in cells),
                        names[id_],
                        round(u, 4) if u else "",
                        *en,
                        heights.get(id_, ""),
                        *wall.v[:2].round(9),
                        ref,
                        (
                            "observed type / estimated station"
                            if id_
                            else "estimated subdivision"
                        ),
                    ]
                )
            label(right + 5, y + 169, "%.2f" % wall.l, 15)
    label(
        54,
        1180,
        "D = paired doors    S = single    g = fixed glass    n = narrow sidelight    P = pier. Modeled stations are estimates.",
        21,
    )
    im.save("previews/Schedule.png")
