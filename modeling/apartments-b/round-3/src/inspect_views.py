"""Review the matched captures, and chart the extent of the photographic evidence."""

import json
from pathlib import Path

import numpy as np
from PIL import Image

R = Path(__file__).resolve().parents[1]
views = R / "views"
work = R.parent / ".work/r3"


def pixels(p):
    with Image.open(p) as im:
        assert im.size == (1480, 930)
        return np.array(im.convert("RGB"), dtype=np.int16)


def difference(a, b):
    d = np.abs(a - b).max(2)
    return dict(
        maximum=int(d.max()),
        over_8=int((d > 8).sum()),
        over_24=int((d > 24).sum()),
        mean=float(d.mean()),
    )


out = {}
for name in ["OuterLead", "InnerLead", "Parking", "Court", "CourtAngle", "InnerRun", "Pier"]:
    a, b = [pixels(views / (name + "-" + s + ".png")) for s in ("before", "after")]
    row = {"change": difference(a, b)}
    if name in ("Pier", "InnerRun", "CourtAngle"):
        for j in ["depth", "left", "right"]:
            row[j] = difference(b, pixels(work / (name + "-" + j + ".png")))
    out[name] = row
(views / "comparisons.json").write_text(json.dumps(out, indent=2) + "\n")


def x(u):
    return 64 + (u + 46) * 13


lines = [
    """<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="452" viewBox="0 0 1060 452">
<defs><pattern id="unknown" width="9" height="9" patternUnits="userSpaceOnUse"><rect width="9" height="9" fill="#eae8e1"/><path d="M0 9L9 0" stroke="#c8c4ba"/></pattern></defs>
<rect width="1060" height="452" fill="#fbfaf6"/>
<g font-family="Helvetica Neue,Arial,sans-serif" fill="#213a41">
<text x="64" y="40" font-weight="700" font-size="22">Building B   /   Ground-floor evidence</text>
<text x="995" y="40" text-anchor="end" font-size="15">Both walls aligned to increasing U in metres →</text>"""
]


def rect(a, b, y, h, col):
    lines.append(
        f'<rect x="{x(a):.2f}" y="{y}" width="{(b - a) * 13:.2f}" height="{h}" fill="{col}"/>'
    )


for u in range(-40, 26, 5):
    lines.append(
        f'<path d="M{x(u)} 84 V340" stroke="#e1e0de"/><text x="{x(u)}" y="76" text-anchor="middle" font-size="14">{u}</text>'
    )
for y, label, a, b, p in [
    (136, "Parking   /   0–1–2", -45.49, 25.36, -18.84),
    (280, "Court   /   4–3", -31.08, 25.50, -19.33),
]:
    lines.append(f'<text x="{x(a)}" y="{y - 19}" font-weight="700" font-size="17">{label}</text>')
    rect(a, b, y, 52, "url(#unknown)")
    lines.append(
        f'<path d="M{x(p)} {y - 8} v73" stroke="#aa263b" stroke-width="3"/><circle cx="{x(p)}" cy="{y + 26}" r="6" fill="#aa263b"/><text x="{x(p)}" y="{y + 84}" fill="#aa263b" font-weight="600" text-anchor="middle">U {p}</text>'
    )
rect(-21.156, -14.488, 123, 9, "#c17c20")
lines.append(
    f'<text x="{x(-13.7)}" y="125" fill="#905709" font-size="15">Elevated returns only · underside hidden</text>'
)
windows = json.load(open(R / "fit.json"))["fitted_intervals_U_m"]
rect(windows[0][0], windows[-1][1], 280, 52, "#c4b094")
for a, b in windows:
    rect(a, b, 280, 52, "#246e78")
lines.append(
    f'<text x="{x(-2)}" y="266" font-size="15" fill="#246e78">EP04 · 11 glazed bays and intervening piers</text>'
)
for i, col, label in [
    (64, "url(#unknown)", "Unresolved base"),
    (290, "#aa263b", "Map lead only"),
    (499, "#246e78", "Glazing estimate"),
    (748, "#c4b094", "Pier estimate"),
]:
    lines.append(
        f'<rect x="{i}" y="392" width="22" height="16" fill="{col}"/><text x="{i + 33}" y="406" font-size="15">{label}</text>'
    )
lines.append(
    '<text x="64" y="435" font-size="13">Plan stations only. Vertical dimensions are symbolic. Map leads © OpenStreetMap contributors, ODbL. No threshold located.</text></g></svg>'
)
(R / "stations.svg").write_text("\n".join(lines) + "\n")
