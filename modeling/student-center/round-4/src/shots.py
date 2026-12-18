import json
from entries import *
from pathlib import Path
root=Path('../../../master-round-4')
def camera(v,delta=0):
 x,y,z=v
 return [*((np.array([x+155235,187849-z])-O)@R.T+S.v*delta),35+y]
before=json.load(open('src/cameras.json'))
shots={key:before[key] for key in ['street','entrance','court','plazaDoor','soffit','reverse','roof']}
view=json.load(open(root/'assets/views.json'))['shots']['Entrance']
shots['master']=[camera(view['eye']),camera(view['target']),np.degrees(2*np.arctan(18/(24*1.6))),1200,750]
for key,row in json.load(open(root/'build/lsc/live.json')).items():
 for match,delta in [('fixed',0),('match',-recess)]:
  shots[match+key[4:]]=[camera(row['eye'],delta),camera(row['target'],delta),row['fov'],row['w'],row['h']]
for name,a,b,fov in [('passage',[-15,2.17,1.55],[-3.7,1.91,1.63],54),('threshold',[-2,4.7,1.53],[-1.48,0,1.46],55),('tip',[4,13,1.60],[-1,6,2.05],52)]:
 shots[name]=[D.pt(*a[:2],D.height+a[2]),D.pt(*b[:2],D.height+b[2]),fov,1200,750]
Path('.work/shots.json').write_text(json.dumps(shots,indent=1))
