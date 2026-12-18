"""Offline plan of integrated paving, treads and clear paths."""

from PIL import ImageFont
from apron import SLABS, FEET
from contact import *

im = Image.new("RGB", (1400, 1290), "#f6f5ef")
d = ImageDraw.Draw(im)


def label(x, y, msg, size=21, ink="#233743", bold=False):
    f = ImageFont.truetype(
        "/System/Library/Fonts/Supplemental/Arial" + (" Bold" if bold else "") + ".ttf",
        size,
    )
    d.text((x, y), msg, font=f, fill=ink)


def pt(u, v):
    return (116 + (u + 132) * 38, 180 + (-71.5 - v) * 38)


def rect(x, y, X, Y, fill, border="#f6f5ef"):
    d.rectangle((*pt(x, Y), *pt(X, y)), fill, outline=border, width=2)


label(60, 39, "4177    /    Entrance and paving limits", 37, bold=True)
label(
    60,
    101,
    "Street frame   ·   +V points northeast   ·   Plan in metres   ·   Heights in NAVD88   ·   Estimated geometry",
)
for u in [-132, -130, -125, -120, -115, -110, -108.5]:
    x, _ = pt(u, -71.5)
    label(x - 24, 145, str(u), 17)
    d.line((x, 180, x, 1047), fill="#dadbd4")
for v in [-72, -75, -80, -85, -90, -94]:
    _, y = pt(-132, v)
    label(48, y - 9, str(v), 19)
    d.line((105, y, 1010, y), fill="#dadbd4")
for k, v, V in [("NE", -73.54, -71.75), ("SW", -94.1, -90.65)]:
    rect(-132, v, -108.5, V, "#b3ded6", "#3a807e")
    x, y = pt(-131.7, (v + V) / 2)
    label(x, y - 12, k + "   /   " + str(round(V - v, 2)) + " m", 20, bold=True)
for name, x, y, X, Y, h in SLABS:
    rect(
        x,
        y,
        X,
        Y,
        {35.63: "#e1d6bf", 35.535: "#ce9e73", 35.44: "#aa623e", 35.53: "#ce9e73"}[h],
    )
for x, y, z in FEET:
    d.ellipse([t + off for off in [-5, 5] for t in pt(x, y)], fill="#222e37")
for x, X in [(-129.1, -115.65), (-115.65, -112.75)]:
    rect(x, -84.1, X, -74.45 if x == -129.1 else -78.15, "#415662")
label(315, 447, "Lantern", 26, "white", True)
label(750, 529, "Clock", 21, "white", True)
label(280, 751, "Landing     35.630", 24, bold=True)
for i, r in enumerate(csv.DictReader(open("../../../master/audit/grades.csv"))):
    if r["id"] == "A" and r["where"] == "Under bridge":
        x, y = pt(float(r["u"]), float(r["v"]))
        d.ellipse((x - 5, y - 5, x + 5, y + 5), "#154f4d")
        label(x + 14, y - 10, format(grade(-122, float(r["v"]))[0], ".3f"), 17)
rows = list(csv.DictReader(open("contact.csv")))[1:8]
for n, (k, row) in enumerate(
    zip(
        [
            "Front upper",
            "Front lower",
            "SW upper",
            "SW lower",
            "NE upper",
            "NE lower",
            "NE rear",
        ],
        rows,
    )
):
    h = str(round(float(row["min_clearance_m"]) * 1000))
    label(1058, 290 + n * 44, k, 20)
    label(1245, 290 + n * 44, h + " mm", 20, bold=True)
label(1058, 187, "Minimum tread height", 22, bold=True)
label(1058, 218, "above existing site", 22, bold=True)
label(1058, 668, "Under the bridges", 22, bold=True)
label(1058, 722, "SW     4.337 m clear", 21)
label(1058, 766, "NE      4.323 m clear", 21)
label(1058, 865, "Black dots on steps", 19, bold=True)
label(1058, 894, "mark rail feet.", 19)
label(1058, 938, "Green dots mark", 19, bold=True)
label(1058, 967, "master grade probes.", 19)
label(
    62,
    1100,
    "Blue-green strips show the tested clear corridors on the integrated Round 2 paving.",
    22,
)
label(
    62, 1145, "Use paving.csv for strip limits and joints.csv for edge elevations.", 22
)
label(
    62,
    1201,
    "RuLive   /   Apartments A     •     Offline fit study     •     Ground from master GLB, 16 December 2026",
    18,
    "#586f77",
)
im.save("previews/Fit.png")
