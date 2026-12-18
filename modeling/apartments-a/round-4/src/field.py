"""Geometry located from the December exterior set. No extracted imagery."""
from mesh import *
from letters import label
from shop_detail import roundel

def west(w):
    # NW ground row at Henry's, in outside view from the passage.
    # Recessed opaque fills below a short band of two lights.
    group("HenryRear")
    for i in range(8):
        a=i*2.57;b=a+2.57
        l=a+.39;r=b-.39
        w.flat('Base',a,l,34.35,39.85)
        w.flat('Base',r,b,34.35,39.85)
        w.jamb('Cap',l,r,34.48,39.85,0,-.096)
        w.flat('Silver',l,r,34.48,39.05,-.096)
        w.flat('Glass',l,r,39.05,39.85,-.096)
        u=(l+r)*.5
        for x in (l,u-.024,r-.048):
            w.bar('Metal',x,x+.048,39.025,39.85,-.03,-.104)
        for z in [39.025,39.795]:
            w.bar('Metal',l,r,z,z+.05,-.039,-.118)
        w.flat('Joint',u-.009,u+.009,35.18,39.023,-.089)
        for z in [35.26,36.5,37.79]:
            w.flat('Joint',l,r,z,z+.018,-.088)
        if i==5:
            w.flat('Vents',l,r,37.79,39.02,-.072)
            for z in np.arange(37.85,39,.1):w.flat('Metal',l,r,z,z+.025,-.045)
        if i in (3,4):
            w.bar('Metal',l+.12,r-.12,35.16,37.56 if i==3 else 38.4,-.039,-.087)
            w.flat('Cap',u-.012,u+.012,35.2,37.55,-.033)
            if i==4:
                w.flat('Glass',l+.17,r-.17,37.34,38.34,-.025)
                w.flat('Silver',l+.17,r-.17,37.81,37.86,-.019)
    w.flat('Base',8*2.57,w.l,34.35,39.85)
    x=4.58
    w.bar('Iron',x-2.26,x+2.26,37.95,38.51,.073,-.11)
    for k,dx,width,h,style in [('HENRY’S',-1.02,2.31,.468,'Times New Roman Bold'),('Diner',1.2,2.01,.68,'Brush Script')]:
        label(w,k,style,x+dx,38.24,width,h,'Ivory','Iron',.164,.073)
    u=3.5*2.57
    roundel(w,'Iron',u,38.17,.527,.527,.022)
    roundel(w,'Ivory',u,38.17,.492,.492,.028)
    label(w,'HENRY’S','Times New Roman Bold',u,38.33,.67,.12,'Iron','Iron',.033,.033)
    label(w,'Diner','Brush Script',u,38.015,.68,.21,'Iron','Iron',.033,.033)
    group("SouthBase")

def passage():
    group("SWRearTrim")
    # Silver edge, three panel fields and dark channels along the SW soffit.
    cube('Silver',-129.318,-100.18,39.85,-129.21,-94.358,40.25)
    for y in [-98.24,-96.30]:
        cube('Joint',-129.32,y,39.856,-129.319,y+.023,40.25)
        cube('Joint',-129.19,y,39.81,-114.51,y+.028,39.84)
    # Visible rear red R marks on the lowest three bridge tiers. No assumed front repetition.
    w=Wall((-124.3,-84.1),(-124.3,-94.35))
    for j in range(3):
        for u in [1.34,8.77]:
            label(w,"R","Times New Roman Bold",u,42.39+3.388*j,.37,.375,"Crimson","Crimson",-.169,-.169)
    # Intermediate silver shaft on the observed southern line only.
    disk('Silver',-122,-95.1,.318,34.5,39.85,24)
    for x in (-128.7,-122,-115.18):
        disk('Cap',x,-95.1,.335,37.24,37.264,24)
    for x in [-123,-121.7,-120]:
        for y in [-89.18,-85.56]:
            # Flush underside bezels above the protected headroom.
            disk('Cap',x,y,.104,39.846,39.849,12)
            disk('Dial',x,y,.076,39.844,39.846,12)

def qsign(w,x,z):
    w.bar('Ivory',x+.30,x+2.86,z-.248,z+.027,.156,.061)
    label(w,'QDOBA','Arial Black',x-1.37,z+.063,3.27,.61,'Copper','Bronze',.241,.07)
    label(w,'M E X I C A N  E A T S','Arial Bold',x+1.58,z-.11,2.41,.145,'Iron','Iron',.166,.166)
