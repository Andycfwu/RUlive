"""Independent scan diagnostics. Write only aggregate quantities and fit residuals."""
from entries import *
import json,hashlib,csv,struct
from pathlib import Path
raw=(Path.home()/'Downloads/Scaniverse 2026-12-16 165539.glb').read_bytes()
assert hashlib.sha256(raw).hexdigest()=='ef3aff5a0ffad60ec70447b4881733d482a16d277f98bacda716adbbdaa8d3e2'
n=struct.unpack_from('<I',raw,12)[0]
g=json.loads(raw[20:20+n]);p=g['meshes'][0]['primitives'][0]
a=g['accessors'][p['attributes']['POSITION']];view=g['bufferViews'][a['bufferView']]
assert a['count']==214030 and g['accessors'][p['indices']]['count']==293551*3
u,Y,v=np.frombuffer(raw,'<f4',a['count']*3,28+n+view['byteOffset']+a.get('byteOffset',0)).reshape(-1,3).T.astype(float)
c,s=np.cos(.073),np.sin(.073)
X=u*c+v*s;Z=v*c-u*s
def rng(v,a,b):return (v>=a)&(v<b)
def report(key,v):
 q=np.percentile(v,[5,50,95])
 print(key,len(v),*q.round(4))
 return q[1]
print('Measure count P05 median P95 (m)')
door=report('Door Z',Z[rng(X,5,9.48)&rng(Y,.6,2.47)&rng(Z,-3.42,-2.96)])
glass=report('Window Z',Z[rng(X,-1.4,2.2)&rng(Y,.9,3.1)&rng(Z,-3.48,-2.9)])
ground=report('Paving Y',Y[rng(X,6.32,8.21)&rng(Z,-2.75,-1.8)&rng(Y,.05,.32)])
backs=[]
for l,r in [(-1.22,-.39),(2.35,3.16)]:
 m=rng(X,l,r)&rng(Y,1.4,2.64)&rng(Z,-.55,.15)
 report('Pier x',X[m]-8.6)
 backs.append(report('Pier back Z',Z[m&rng(Z,-.48,-.31)])-door)
wall=rng(X,9.62,9.79)&rng(Y,1.3,3.3)
inside_x=report('Wall inner x',X[wall]-8.6)
report('Wall far Z',Z[wall&rng(Z,5.9,6.5)])
assert all(sum(wall&rng(Z,i,i+.5))>=6 for i in np.arange(-2.75,6,.5))
soffit=rng(X,4.9,8.5)&rng(Y,2.8,4.05)
low=report('Soffit Y',Y[soffit&rng(Z,-2.75,-.3)])-ground
fold=report('Step Z',Z[soffit&rng(Z,-.1,.14)&rng(Y,3.03,3.155)])-door
def fit(z,h,mask):
 z,h=z[mask],h[mask]
 pts=[(np.median(z[m]),np.median(h[m])) for a in np.arange(min(z),max(z),.2) if (m:=rng(z,a,a+.2)).sum()>=3]
 return np.polyfit(*np.array(pts).T,1)
slope,intercept=fit(Z,Y-ground,soffit&rng(Z,.24,2.95))
u,v,h,k=np.load('.work/H8D8.npy').T
x,d=((np.c_[u,v]-S.a)@np.array([S.u,S.v]).T).T
roof=(k==6)&rng(x,-5.75,.60)&rng(h,40,41)
flat=report('Class 6 flat H',h[roof&rng(d,.25,1)])
m,b=fit(d,h,roof&rng(d,1.8,4.4))
crease=(flat-b)/m
cap=(k==6)&rng(h,41.5,41.75)&rng(x,-10.1,-5.55)&rng(d,.7,2.4)
mid=report('Frame cap d',d[cap])
report('Frame cap H',h[cap])
side=(k==6)&rng(x,.75,1.85)&rng(d,3,5.5)&(h>41)
report('Wall cap H',h[side])
report('Wall cap d beyond 3',d[(k==6)&rng(x,.75,1.85)&(d>=3)&(d<8.5)&rng(h,41.5,41.8)])
cross=(k==2)&rng(x,.75,1.85)&rng(d,8,8.75)
report('Crossing ground H',h[cross])
limit=d[cross].min()
print('Projected top break',crease,'first ground crossing',limit,'scan slope',slope,'scan high side at step',intercept,'top slope',m)
print('back to window distances',np.array(backs)+door-glass)
print('implied door d from crease, cap and ground upper bound',crease-fold,mid-(np.mean(backs)+.21),limit-(6-door))
with open('fits.csv','w') as stream:
 w=csv.writer(stream);w.writerow(['constraint','unit','reference','door_aligned','residual_aligned','survey_fit','residual_fit','basis'])
 def row(name,target,pred,why,unit='m',fixed=False):
  vals=[pred+(0 if fixed else delta) for delta in (0,-recess)]
  w.writerow([name,unit,*[round(q,5) for q in [target,vals[0],vals[0]-target,vals[1],vals[1]-target]],why])
 row('Fold d',crease,fold,'Top planes extrapolated to intersection vs scan soffit step')
 row('Left post mid d',mid,backs[0]+.21,'Cap median vs observed back plus half nominal shaft')
 row('Right post mid d',mid,backs[1]+.21,'Cap median vs observed back plus half nominal shaft')
 row('Lip d',4.94,6.46,'Round 3 fascia vs approximate scan edge')
 row('Minimum wall reach d',limit,6-door,'Positive residual crosses first ground point')
 row('Nominal wall tip d',limit,wall_end+recess,'Provisional endpoint vs first crossing')
 row('Last side cap support d',max(d[side]),wall_end+recess,'Extrapolation beyond supported high cap')
 row('Flat clear height',low,2.805,'Local scan Y difference',fixed=True)
 row('Wall inner x',inside_x,1.10,'Scan wall vs proposed face',fixed=True)
 row('Underside slope',slope,.218,'14 scan bins','m/m',True)
 row('Roof slope',m,.209,'Top only','m/m',True)
