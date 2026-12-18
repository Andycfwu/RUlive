"""Local panel register. Top-down course numbers from the roof or soffit.
Each tuple is one vertical stack of metal cassettes. Long wing from v2 to v4.
Coordinates are estimates between registered corners. No random decisions.
"""
from frame import W,L,END,TIP,SOFFIT,ROOF,NOTCH,MAIN
# SW on P01/C405. Deep bands in the second and third stacks and paired
# runs crossing the NW return. Short last return at the Beck reveal.
sw=[
 (1,5,9,11),(1,2,3,4,5,8,9,11),(1,2,3,5,6,8,10,11),
 (2,4,7,9,11),(2,6,9,10,11),(4,7,8,9,10,11),
 (3,4,6,10,11),(1,4,7,9),(1,2,3,5,6,10,11),(4,7,9),
 (2,5,8,11),(1,2,3,6,9),(2,4,5,6,9,11),
 (1,4,5,7,9,11),(1,3,4,6,10),(1,2,4,6,9,11),
 (2,3,5,8,11),(1,3,4,6,7,9),(2,5,7,10)]
pier=[(1,5,6,9,11,12,14,18,19,22,24),(2,4,5,7,10,12,15,17,18,21,24),
 (1,3,4,5,8,12,13,16,17,21,24),(1,3,6,7,9,12,15,18,21,23),
 (2,4,6,8,10,12,16,18,20,23,25),(1,3,6,8,10,15,17,21,24)]
base=[(2,5,7),(1,4,7),(3,4,6),(1,2,5,7),(1,4,6)]
# NW visible outer corner C401/V04. Deeper stacks are regularized from V01.
nw=[(1,5,7,10),(1,2,4,6,9,10),(2,4,5,8,11),(1,3,6,7,10,11),
    (2,4,6,9),(1,4,7,9,11),(1,3,5,8,10),(2,5,6,9,10),(1,3,7,10),
    (2,4,7,8,11),(1,3,6,9),(3,5,8,10),(2,4,7,11),(1,4,6,8,11),
    (1,5,8,10),(2,4,7,9),(2,5,7,10),(3,6,8,11),(1,3,6,9),(2,4,7,11),
    (2,5,8,10),(1,3,6,9)]
# Where individual slot ends cannot be read, use explicitly grouped secondary courses.
back=[(1,4,7,9,13,16,20,23,25),(2,4,6,9,12,16,18,22,25),
      (2,5,8,11,14,17,21,24),(1,5,7,10,13,17,20,22,24),
      (3,6,8,10,14,16,19,23,25),(2,5,7,11,15,18,20,22),
      (1,4,8,12,14,17,21,25),(1,3,6,10,13,16,20,23),
      (2,5,8,11,14,16,19,22,25),(2,4,8,12,15,17,21,23),
      (1,3,6,9,13,16,18,22,24),(2,5,8,11,14,18,21,24)]
low=[(2,6),(3,5),(1,4,6),(2,5),(2,6),(1,4),(3,6),(2,4),(1,5),(3,6),(2,5),(1,4)]
def equal(a,b,n):return [a+(b-a)*j/n for j in range(n+1)]
def panels():
    short=equal(0,END,13)+[63.91,68.47,73.03,77.59,82.15,W]
    long=equal(0,MAIN,10)+equal(MAIN,L,12)[1:]
    for side,edges,z,h,n,bays in [
        ('SW',short,SOFFIT,ROOF-.08,13,sw),('SW',short[13:],NOTCH,SOFFIT,27,pier),
        ('SW',short[13:18]+[TIP],35.58,NOTCH,9,base),
        ('NW',long,SOFFIT,ROOF-.08,13,nw),('NW',long[10:],40.76,SOFFIT,27,back),
        ('NW',long[10:],36.25,40.76,8,low)]:
        assert len(edges)==len(bays)+1
        for i,slots in enumerate(bays):
            a,b=edges[i:i+2]
            if side=='SW':basis='P01 C405 V01';confidence='medium' if z>=NOTCH and b<W else 'low'
            else:basis='C401 V04' if b<=MAIN else 'V01';confidence='medium' if b<20 else 'low'
            if z<40.76:confidence='low'
            yield side,a,b,z,h,n,slots,basis,confidence
