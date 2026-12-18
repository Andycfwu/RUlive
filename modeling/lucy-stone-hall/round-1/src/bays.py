from check import *
from collections import Counter
raw=np.vstack([np.load(R/'.work'/f'{k}.npy') for k in ['H8D8','I8C5','I8C9']])
inside=sh.contains_xy(ring,*raw[:,:2].T)
ground=raw[inside&(raw[:,3]==2)]
assert len(ground)==944
walk=sh.from_wkb((R/'.work/walk.wkb').read_bytes())
ct=rows(R/'contacts.csv')
def stations(i):
 stations=[0,length[i]]
 for r in ct:
  if not r['id'].startswith('P%03d'%i):continue
  stations.append(round(project(i,np.array([float(r['E']),float(r['N'])])-origin)[0],3))
 if i in (20,109):
  stations.extend([16.1] if i==20 else [11.2,41.8])
 return sorted(stations)
def cases(i,start,end):
 s=(start+end)/2
 if i==109 and 1.2<s<10.85:return 'confirmed open','V01 17:28–31','mouth only, low split confidence','temporary rear at 5 m'
 if i==109 and 42.45<s<56.45 or i==20 and 1.45<s<15.45:return 'confirmed open','P01 or P02','daylight in signed group, low tie','common axis assumed'
 if i==105 or i==104 or i==103 and s>65 or i==106 and s<10:return 'partially filled','V01 17:35–49','medium group, low limits','tall panels behind piers'
 if i==113 and end-start>1:return 'enclosed','V02 00:18','low projected sign tie','framed study'
 return 'unknown','G01 and LAS','low below roof','proxy only'
bays=[];summ=[]
for i in range(134):
 s=stations(i);k=owner(i)
 u,d=project(i,ground[:,:2]).T
 for j,(start,end) in enumerate(zip(s,s[1:])):
  l=end-start
  c=cases(i,start,end)
  w=(u>=start)&(u<end)&(d<0)&(d>=-5)
  pi=point(i,(start+end)*.5)
  direction=point(i,(start+end)*.5,-1)-pi
  front=ray([*(pi-direction*.5),38.39],[*(pi+direction*22),38.39])
  rev=ray([*(pi+direction*22),38.39],[*(pi-direction*.5),38.39])
  bays.append([f'F{i:03}.{j+1}',round(start,3),round(end,3),*c,int(w.sum()),round(max(-d[w]),3) if w.any() else '',*front,*rev])
 a=[r for r in rows(R/'approach.csv') if int(r['face'])==i]
 stats=[]
 for off in [1,3.5]:
  y=[r for r in a if float(r['distance'])==off];h=[float(r['Hnearby']) for r in y if r['Hnearby']]
  stats.extend([len(y),len(h),sum(bool(r['H5']) for r in y),sum(bool(r['Hfit']) for r in y),min(h) if h else '',max(h) if h else ''])
 summ.append([i,k,*stats])
table('bays.csv','bay start end visible_group_only cue registration model ground_raw_n max_inset front_H38.39 m_front reverse_H38.39 m_reverse',bays)
table('stations.csv','face wing n1 survey1 base1 fit1 min1 max1 n35 survey35 base35 fit35 min35 max35',summ)
print(Counter(r[3] for r in bays))
for k in [20,109,103,105,106,91,102]:
 a=[r for r in bays if r[0].startswith(f'F{k:03}')];print(k,sum(r[7] for r in a),max((r[8] or 0) for r in a))
# Sightline alternatives are data only. No backed study in the web geometry.
studies=[]
for name,i,station,dist,hold in [('Link',91,4.6,4.65,'Hold_Link'),('Elbow',109,5.4,17.95,'Hold_BrickRear'),('Signed',109,49.5,18,'')]:
 for j in [-1,0,1]:
  x=point(i,station+j,1.2);y=point(i,station+j,-dist-1.2)
  for opt in ['candidate','sensitivity']:
   start=[*x,38.39];end=[*y,38.39]
   first,along=ray(start,end,(hold,) if opt=='sensitivity' else ())
   if opt=='sensitivity' and name=='Signed':first,along='opaque midplane trial',10.2
   studies.append([name,opt,station+j,hold or 'add section at -9 m',first,along])
table('alternatives.csv','group state station isolate first_hit range',studies)
# Reserve for sightlines only, no site or circulation decision.
keep=[]
for id,p in [('Loop',rect(109,47.4,51.65,-20.5,2.4)),('Brick',rect(109,2,6.3,-4.95,2.25)),('Light',rect(105,1.0,3.35,-1.41,2.25)),('Side',rect(106,1.45,4.55,-1.41,2.25)),('NeckHold',rect(91,.25,8.8,-5.6,1.))]:
 for j,xy in enumerate(list(p.exterior.coords)[:-1]):
  keep.append([id,j,*np.round(origin+xy,4),S])
table('reserve.csv','study vertex E N soffit_trial',keep)
# Projected samples can belong to the adjoining corner. Require nearest source edge separately.
rawfaces=[]
for i in [20,109,103,104,105,106,91,102,130]:
 s,depth=project(i,ground[:,:2]).T
 sel=(s>0)&(s<length[i])&(depth<0)&(depth>=-5)
 nearest=sh.distance(ring.boundary,sh.points(ground[sel,:2]))
 same=np.isclose(nearest,-depth[sel],atol=.001)
 rawfaces.append([i,sel.sum(),int(sum(same)),round(max(nearest[same],default=0),3)])
table('under.csv','face n_projection n_nearest max_nearest_inset',rawfaces)
# Sightline intercepts compare the two actual approach directions to the control segments.
out=[]
for label,i,x,y in [('Brick',109,[489,477.5],[524,483.55]),('Light',105,[481,468],[511,452.5]),('Loop',20,point(109,49.5,4),point(109,49.5,-22)),('SouthCircle',103,[492,412],point(103,34,-4))]:
 a,b0=np.array(x),np.array(y);line=sh.LineString([a,b0]);hit=line.intersection(sh.LineString([v[i],v[i+1]]))
 n,d=ray([*a,38.39],[*b0,38.39])
 if hit.is_empty: print(label,'different face',line.intersection(ring.boundary));continue
 out.append([label,i,*(a+origin),*(np.round(np.array(hit.coords[0])+origin,4)),round(project(i,hit.coords[0])[0],4),n,d])
table('sightlines.csv','cue face fromE fromN edgeE edgeN station hit_H38.39 range',out)
for name,start,finish in [('BrickView',[489,477.5],[521.87,483.18]),('LightView',[481,468],[506.09,455.03])]:
 for j,pt in enumerate(list(sh.LineString([start,finish]).buffer(.32,cap_style=2).exterior.coords)[:-1]):
  keep.append([name,j,*np.round(origin+pt,4),S])
table('reserve.csv','study vertex E N soffit_trial',keep)
