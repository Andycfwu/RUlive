from readglb import *
from ground6 import surfaces
import overlap,hashlib
hit=surfaces([154950,187515,155140,187731])
doc,b=decode(R/'model.glb')
for f in ['model.glb','../round-2/model.glb']:
 path=R/f
 issues=overlap.broad(*overlap.load(path,hashlib.sha256(path.read_bytes()).hexdigest()))
 (R/('overlaps.json' if f=='model.glb' else 'before-overlaps.json')).write_text(json.dumps(issues,indent=2))
 print('broad',issues[:2])
out=[]
def record(key,p,z,base=None):
 h,m=hit(p)
 out.append([key,*np.round(p,5),z,h,m,round(z-h,5) if h!=None else '',round(base-h,5) if h!=None and base!=None else ''])
for j,(x,y,u,v) in enumerate(legs,1):
 t=b[f'Incline_{j:02}'].reshape(-1,3);bot=t[t[:,2]<t[:,2].min()+1e-4];z=grade(x,y)
 for k,p in enumerate([[x,y],*np.unique(bot[:,:2],axis=0)]):record(f'S{j:02}.{k}',en(p),z,float(t[:,2].min()))
for a in rows(R/'contacts.csv'):record(a['group']+'_'+a['point'],np.array([float(a['E']),float(a['N'])]),float(a['H']))
for r in rows(R/'road.csv'):
 for x in [ROAD[0],46.25,ROAD[1]]:
  y=float(r['Y']);record(f'X{x}_Y{y}',en([x,y]),road(y))
for j,r in enumerate(rows(P/'approaches.csv')):
 for off in [1.,3.5]:record('approach'+str(j)+'_'+str(off),np.array([float(r['E']),float(r['N'])])+off*np.array([float(r['outward_E']),float(r['outward_N'])]),float(r['near_H' if off==1 else 'far_H'] or 'nan'))
table('expanded.csv','id E N proposed_H H6 surface delta_m base_delta_m',out)
for tag in ['S','X','Lobby','End','approach']:
 a=[r for r in out if r[0].startswith(tag)];z=[r[-2] for r in a if r[-2]!='' and np.isfinite(r[-2])]
 print(tag,len(a),sum(r[4]!=None for r in a),min(z,default=None),max(z,default=None),set(r[5] for r in a))
print(*[r for r in out if r[0] in ('S08.0','S09.0')])
from ground6 import load,c,s,sh
# Project the actual asphalt triangles to plan. Slice only the connected piece through the trial centre.
patch=[]
for n,m,t in load(R/'.work/master.glb',lambda n:n=='Terrain / Fit Asphalt'):
 a=xy(t[:,:,:2]@np.array([[c,-s],[s,c]])+[155300,187845])
 a=a[((a.max(1)>[25,-8])&(a.min(1)<[70,28])).all(1)]
 patch.extend(sh.polygons(a))
surface=sh.union_all(patch)
slices=[]
for y in sorted(set([float(r['Y']) for r in rows(R/'road.csv')]+[a for leg in legs[-3:] for a in leg[1::2]])):
 seg=sh.LineString([(26,y),(70,y)])&surface
 parts=[p for p in sh.get_parts(seg) if p.bounds[0]<46.25<p.bounds[2]]
 if len(parts)!=1:continue
 lo,_,hi,_=parts[0].bounds
 slices.append([y,lo,hi,lo-40.5,hi-52,hi-lo])
table('asphalt.csv','Y Xmin Xmax low_to_test high_to_test width',slices)
print('slices',len(slices),[(round(a,2),round(b,2),round(c,2)) for a,b,c,*_ in slices if a in (3.66,18.61,8.22)])
summary=[]
for j,(x,y,u,v) in enumerate(legs,1):
 t=np.vstack([d for k,d in b.items() if k in (f'Incline_{j:02}',f'Sleeve_{j:02}')])
 box=sh.MultiPoint(t[:,:,:2].reshape(-1,2)).convex_hull
 summary.append([j,x,y,u,v,round(np.hypot(x-u,y-v),3),round(box.distance(surface),4),box.intersection(surface).area])
table('axes.csv','axis x0 y0 x1 y1 rake_plan_m projected_gap_to_local_asphalt_m projected_overlap_m2',summary)
