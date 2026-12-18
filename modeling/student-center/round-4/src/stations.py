"""Generate coordinates in the original Round 3 frame (proposed seam at d=-recess)."""
from entries import *
from pathlib import Path
import json
rows=[]
def add(group,name,x,d,h=None,f=S):
 rows.append(dict(group=group,name=name,x=x,d=d,E=f.en(x,d)[0],N=f.en(x,d)[1],H=h))
for f,name,d in [(S,'Street',-recess),(P,'Plaza',0)]:
 for i,(a,b) in enumerate([f.opening,*f.pairs]):
  for label,x in zip(['left','center','right'],[a,(a+b)/2,b]):
   for delta in [0,.10]:
    add('stations',name+'_'+('pair'+str(i) if i else 'opening')+'_'+label+('_out' if delta else ''),x,d+delta,f.height,f)
# Landing is an extension of existing level paving with relief confined under masonry.
for i,(x,d) in enumerate([(landing_left,landing_back),(inside,landing_back),(inside,landing_front),(landing_left,landing_front),(landing_left,landing_back)]):
 add('approach','perimeter_'+str(i),x,d,S.height)
for d in [-recess,-recess+.1,-.25,0,2,landing_front,5.55,7,wall_end,8.5,10]:
 for x in [-8.,landing_left,-3.55,-1.35,.88,inside,outside]:
  h=np.interp(d,[landing_front,5.55,7,8.5],[36.67,36.666,36.655,36.64])
  hold=x in [-8.,outside] or d==10 or (x==inside and d>=8.5)
  add('approach','hold' if hold else 'paving',x,d,None if hold else h)
for x in [-8.,landing_left,-3.55,-1.35,.88,inside,outside]:
 for d in [landing_back-.45,landing_back]:
  hold=x in [-8.,outside] or d<landing_back
  add('approach','hold' if hold else 'paving',x,d,None if hold else S.height)
for j,(l,r) in enumerate(piers):
 for x in np.linspace(l-.032,r+.032,3):
  for d in np.linspace(back-.032,back+.452,3):add('grade','pier_'+str(j+1),x,d)
for x in np.linspace(-15,-1.35,15):
 for d in [-recess+.45,-recess+1.43,back-.24]:add('grade','passage',x,d)
for d in [-recess+.16,0,2,4.94,5.55,7,wall_end]:
 for x,label in [(inside-.044,'wall_in'),(outside,'wall_out')]:
  add('grade',label,x,d,None if x==outside else np.interp(d,[4.94,5.55,7,8.5],[36.67,36.666,36.655,36.64]))
for x in [-3.59,.89]:add('grade','foundation',x,-recess+.16,S.height)
for name,x,d in [('seat_start',seat_start,back+.21),('seat_end',piers[0][0]-.032,back+.21)]:
 add('site',name,x,d)
for name,x,depth in [('bench_1',-16.4,3.55),('bench_2',-12.34,3.55),('planter_1',-18.55,3.72),('planter_2',-14.31,3.68),('planter_3',-10.48,3.72),('bin_1',-4.57,2.80),('bin_2',-3.88,2.82),('table',.54,2.79),('chair_1',.26,2.25),('chair_2',.30,3.38),('red_box',.69,4.82),('paver_band_reference',-5.85,3.0),('lamp_bracket',inside,5.55+recess)]:
 add('site',name,x,depth-recess)
Path('.work/probes.json').write_text(json.dumps(rows))
