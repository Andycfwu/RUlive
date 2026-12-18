"""Entrance surfaces. Levels are NAVD88, not heights above a common grade."""

from mesh import group, cube, disk, block

LEVEL = 35.63
SW, NE = -89.8, -74.35
BACK, FRONT = -130.0, -110.0
MID, TOE = -109.30, -108.59
HIGH, LOW = 35.535, 35.44
# A separate footprint per exposed level keeps checks independent of trim.
SLABS = [
    ("Landing", BACK, SW, FRONT, NE, LEVEL),
    ("FrontUpper", FRONT, SW, MID, NE, HIGH),
    ("FrontLower", MID, SW - 0.84, TOE, NE + 0.80, LOW),
    ("SWUpper", -113.25, SW - 0.42, MID, SW, HIGH),
    ("SWLower", -111.05, SW - 0.84, MID, SW - 0.42, LOW),
    ("NEUpper", -114.25, NE, MID, NE + 0.40, HIGH),
    ("NELower", -111.65, NE + 0.40, MID, NE + 0.80, LOW),
    ("NERear", BACK, NE, -122.0, NE + 0.4, 35.530),
]
FEET = [
    (x, y, z) for y in (-89.42, -74.73) for x, z in ((-110.24, LEVEL), (-108.79, LOW))
]


def apron():
    for name, x, y, X, Y, z in SLABS:
        group(name)
        cube("Base", x, y, 34.90, X, Y, z)
    group("Thresholds")
    # Thin cap and joint returns on each exposed riser. No projecting plates in the soil.
    for x, z, i in [(FRONT, LEVEL, 0), (MID, HIGH, 1), (TOE, LOW, 2)]:
        cube(
            "Metal",
            x - 0.055,
            SW - i * 0.42 + 0.003,
            z - 0.022,
            x + 0.006,
            NE + i * 0.4 - 0.003,
            z + 0.004,
        )
    for y in [SW, NE]:
        sign = -1 if y == SW else 1
        reaches = (-113.25, -111.05) if y == SW else (-114.25, -111.65)
        run = 0.42 if y == SW else 0.4
        for i, (x, X, z) in enumerate(
            [(BACK, FRONT, LEVEL), (reaches[0], MID, HIGH), (reaches[1], TOE, LOW)]
        ):
            edge = y + sign * i * run
            a, b = sorted((edge - 0.048 * sign, edge + 0.006 * sign))
            cube("Metal", x, a, z - 0.022, X - 0.056, b, z + 0.004)
    cube("Metal", BACK, NE + 0.352, 35.508, -122.0, NE + 0.406, 35.534)
    for i in range(18):
        y = SW + 0.56 + i * 0.843
        for x, X, z in [
            (-112.74, -110.06, LEVEL),
            (FRONT, MID - 0.06, HIGH),
            (MID, TOE - 0.06, LOW),
        ]:
            cube("Vents", x, y, z, X, y + 0.009, z + 0.003)
    group("Transitions")
    for x, y, z in FEET:
        disk("Metal", x, y, 0.082, z, z + 0.02, 20)
        disk("Metal", x, y, 0.03, z + 0.018, z + 0.947, 16)
    slope = (LOW - LEVEL) / 1.45
    for y in (-89.42, -74.73):
        block(
            "Metal",
            (-110.43, y - 0.026, LEVEL + 0.93 - 0.19 * slope),
            (1.83, 0, 1.83 * slope),
            (0, 0.052, 0),
            (0, 0, 0.052),
        )
