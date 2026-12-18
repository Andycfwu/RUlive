"""Entrance surfaces. Levels are NAVD88, not heights above a common grade."""
from mesh import group,cube,disk,block

LEVEL = 35.63
SW, NE = -89.8, -74.35
BACK, FRONT = -130., -110.
MID, TOE = -109.30, -108.59
HIGH, LOW = 35.535, 35.44
# A separate footprint per exposed level keeps checks independent of trim.
SLABS = [
    ("Landing", BACK, SW, FRONT, NE, LEVEL),
    ("FrontUpper", FRONT, SW, MID, NE, HIGH),
    ("FrontLower", MID, SW-.84, TOE, NE+.80, LOW),
    ("SWUpper", -113.25, SW-.42, MID, SW, HIGH),
    ("SWLower", -111.05, SW-.84, MID, SW-.42, LOW),
    ("NEUpper", -114.25, NE, MID, NE+.40, HIGH),
    ("NELower", -111.65, NE+.40, MID, NE+.80, LOW),
    ("NERear", BACK, NE, -122., NE+.4, 35.530),
]
FEET = [(x,y,z) for y in (-89.42,-74.73) for x,z in ((-110.24,LEVEL),(-108.79,LOW))]

def apron():
    for name,x,y,X,Y,z in SLABS:
        group(name)
        cube("Base",x,y,34.90,X,Y,z)
    group("Thresholds")
    # Thin cap and joint returns on each exposed riser. No projecting plates in the soil.
    for x,z,i in [(FRONT,LEVEL,0),(MID,HIGH,1),(TOE,LOW,2)]:
        cube("Metal",x-.055,SW-i*.42+.003,z-.022,x+.006,NE+i*.4-.003,z+.004)
    for y in [SW,NE]:
        sign=-1 if y==SW else 1
        reaches=(-113.25,-111.05) if y==SW else (-114.25,-111.65)
        run=.42 if y==SW else .4
        for i,(x,X,z) in enumerate([(BACK,FRONT,LEVEL),(reaches[0],MID,HIGH),(reaches[1],TOE,LOW)]):
            edge=y+sign*i*run
            a,b=sorted((edge-.048*sign,edge+.006*sign))
            cube("Metal",x,a,z-.022,X-.056,b,z+.004)
    cube("Metal",BACK,NE+.352,35.508,-122.,NE+.406,35.534)
    for i in range(18):
        y=SW+.56+i*.843
        for x,X,z in [(-112.74,-110.06,LEVEL),(FRONT,MID-.06,HIGH),(MID,TOE-.06,LOW)]:
            cube("Vents",x,y,z,X,y+.009,z+.003)
    group("Transitions")
    for x,y,z in FEET:
        disk("Metal",x,y,.082,z,z+.02,20)
        disk("Metal",x,y,.03,z+.018,z+.947,16)
    slope=(LOW-LEVEL)/1.45
    for y in (-89.42,-74.73):
        block("Metal",(-110.43,y-.026,LEVEL+.93-.19*slope),
              (1.83,0,1.83*slope),(0,.052,0),(0,0,.052))
