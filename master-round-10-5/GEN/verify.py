"""Read only model, REG, GEO, R8 and KIT. No scene exports."""
from network import *
import generate as G
from inspect_mesh import cases,cut,read
from collections import defaultdict
@lru_cache(12)
def kit(k,l):
 r=finishes.get((k,l))
 if not r:return None
 b=fetch(KIT/r['path']);assert sha(b)==r['sha256']
 t=read(b)
 return sample.Surface(t[abs(np.linalg.det(t[:,:2,:2]-t[:,2:,:2]))>1e-9])
def hosts(p,keys):
 ss=list(surfaces(p,keys))
 for k in keys:
  for l in (0,1):
   s=kit(k,l)
   if s:ss.append(('KIT'+str(l),s))
 return ss
def stats(v):
 a=np.array(v);a=abs(a[np.isfinite(a)])
 return [len(a)]+([round(float(x),5) for x in [np.median(a),np.mean(a),np.quantile(a,.90),np.quantile(a,.95),a.max()]] if len(a) else [None]*5)
def values(xy,ss,lod='1',kit=False):
 z=np.full(len(xy),-np.inf)
 for key,s in ss:
  if key=='R8' or key==lod or kit and key=='KIT'+lod:
   j,_,h=s.hits(xy);np.maximum.at(z,j,h)
 return z
def edgecheck(base,ss,cap):
 edges=boundary(base)
 length=np.linalg.norm(edges[:,1]-edges[:,0],axis=1)
 vtx={tuple(p[:2]):p[2] for p in base.reshape(-1,3)}
 heights=np.array([[vtx[tuple(a)],vtx[tuple(b)]] for a,b in edges])
 out={};exposed=[[],[]];sources=set();bottom=[];roof=[];coords=[];ground=[]
 for name,a,u,z,xy,cuts,j in contacts(edges,ss):
  hh=(1-u)*heights[a,0]+u*heights[a,1]
  bottom.extend(z-hh);ground.extend(z);coords.extend(xy);sources.add(name)
  count=sh.get_num_coordinates(cuts)
  idx=np.cumsum(count)-count
  ends=idx+count-1
  fractions=np.sort(np.column_stack((u[idx],u[ends])),axis=1).clip(0.,1.)
  for l in range(2):
   if name in [str(l),'R8']:exposed[l].append((a[idx],fractions))
  # vertical cap on every intersected segment. Upper surfaces beside
  # steps may coexist. Highest surface is for the burial screen only.
  r=cap.z(xy)
  roof.extend((r-z)[np.isfinite(r)])
 assert bottom and roof
 q=coords[int(np.argmin(bottom))]
 m=coords[int(np.argmax(bottom))]
 for l,x in enumerate(exposed):
  # count once per layer despite coincident source triangles
  # Merge by edge station. Near-coincident samples on different triangles
  # can differ by microns in XY, inflating the 2D union length.
  intervals=defaultdict(list)
  for ids,frac in x:
   # Each hit is a point or a segment. IDs alone do not identify source
   # triangles, so take the lower and upper fraction per clip below.
   for idx,lo,hi in zip(ids,frac[:,0],frac[:,1]):intervals[int(idx)].append((lo,hi))
  missing=0.
  for idx,dist in enumerate(length):
   end=0.
   for lo,hi in sorted(intervals[idx]):
    missing+=max(0.,lo-end)*dist
    end=max(end,hi)
   missing+=max(0.,1-end)*dist
  out['gap_'+str(l)]=round(float(missing),6)
 return dict(**out,metres=round(float(length.sum()),4),samples=len(bottom),layers='|'.join(sorted(sources)),min_embed=round(float(min(bottom)),5),max_embed=round(float(max(bottom)),5),worst_E=q[0],worst_N=q[1],deep_E=m[0],deep_N=m[1],host_min=min(ground),host_max=max(ground),min_exposed_H=min(roof))
def reservechecks():
 yield from cases(G.polys)
 for i in ('4146','4178','4177','4181','4158','3893','8433'):
  for j,(p,_,_) in enumerate(custom[i]):
   lane=(p&G.polys[i]).buffer(-.22)
   if lane.area>.02:yield i,f'registered reserve {j+1}',lane
 yield '4177','south mouth',cut('4179',sh.box(-130,-99.85,-113,-94.6))
 yield '4177','north mouth',cut('4179',sh.box(-130,-74.04,-113,-66))
 ring=np.loadtxt(M/'research/livingston/4181/measurements/footprint.csv',delimiter=',',skiprows=1,usecols=(2,3))
 O=ring[2];u=ring[1]-O;u/=np.linalg.norm(u)
 yield '4181','full road',sh.transform(sh.box(40.5,-6,52,26),lambda a:a@np.array([u,[-u[1],u[0]]])+O)
def test_lanes(i,lod,cap,down,base,ss,tests):
 results=[]
 for a,name,lane in tests:
  if a!=i:continue
  area=(cap&lane);hit=(base&lane).area
  _,under,_=TIN(down).clip(area) if area.area else (0,None,None)
  hi=[];covers=[]
  for _,s in ss:
   ids=s.tree.query(area,predicate='intersects')
   if len(ids):
    _,_,h=TIN(s.t[ids]).clip(area)
    if h:hi.append(h)
    covers.extend(s.tree.geometries[ids])
  missing=(area-sh.union_all(covers)).area if area.area else 0
  results.append(dict(id=i,lod=lod,test=name,projected=round(area.area,4),intrusion=round(hit,6),no_host_m2=round(missing,5),under=under,highest=max(hi) if hi else None,clearance=round(under-max(hi),4) if hi and under else None))
 return results
def benchmark(i,d,p,q,pts,ss,up,l,storage):
 label=G.catalog[i]['campus'] or 'unassigned'
 def error(metric,x):
  x=x[np.isfinite(x)]
  if not len(x):return
  storage[metric].extend(x)
  tests.append(dict(id=i,campus=label,lod=l,metric=metric,**dict(zip(('n','median_abs','mean_abs','p90','p95','max'),stats(x)))))
 tests=[]
 if l==1:
  if len(pts):
   error('GEO_held_floor',values(pts[:,:2],ss)-pts[:,2])
   error('ring_scalar_vs_floor',d['grade']-pts[:,2])
  if i in G.training:
   _,est=G.estimate(i,p.area);error('analogue_leave_one_id_out',np.array([est-G.training[i]]))
 if len(q):
  error('actual_roof_all_'+str(l),TIN(up).z(q[:,:2])-q[:,2])
  train=q[~held(q)];test=q[held(q)]
  if len(test)>0 and len(train)>=30:
   error('actual_roof_subset_'+str(l),TIN(up).z(test[:,:2])-test[:,2])
   # Strict cross-validation. Refit from scratch excluding test blocks. Never
   # allow protected roof controls, inherited scalar or inherited fit to leak.
   new={**d,'roof':float(np.median(train[:,2])),'roof_rule':'GEO heights'}
   z=np.full(len(test),new['roof'])
   if l:
    fit=roofs.fit(p,train,new)
    if i in ('8794','8439','8433'):fit=roofs.stepped(p,q,new)
    for zone,_,(h,_) in roofs.zones(fit):
     mask=sh.intersects_xy(zone,*test[:,:2].T)
     z[mask]=[h(pt) for pt in test[mask,:2]] if callable(h) else h
   error('blind_refit_'+str(l),z-test[:,2])
 return tests
def verify():
 global finishes
 G.inputs()
 finishes={(a['cells'][0],a['lod']):a for a in data(KIT/'assets.json') if a['id'].endswith(':finish')}
 assets=data(OUT/'assets.json');meta=data(OUT/'provenance.json')['buildings']
 roles={i for i,r in G.catalog.items() if r['role']!='hold'}
 assert set(meta)==roles and len(assets)==len({(a['id'],a['lod']) for a in assets})==2*len(roles)
 assert len({a['path'] for a in assets})==len(assets)
 assert set(OUT.glob('buildings/*.glb'))=={OUT/a['path'] for a in assets}
 assert sum(d['root']!=None for d in meta.values())==10
 checks=[];scores=[];errs=defaultdict(list);lanes=[];tests=list(reservechecks());solids={};by_id=defaultdict(list)
 for a in assets:by_id[a['id'].split(':')[1]].append(a)
 allcaps={};unmatched=[]
 for i in sorted(meta,key=lambda i:G.catalog[i]['owner_cell']):
  d=meta[i];p=envelope(i,G.polys[i]);ss=hosts(p,d['cells']);q,pts,_=returns(d['cells'],p)
  for a in by_id[i]:
   l=a['lod'];t,up,down,g,bed,base=model(a,d)
   assert a['id']=='building:'+i and a['cells']==G.refs[i] and a['campus']==(G.catalog[i]['campus'] or None)
   assert np.max(abs(np.array(g.bounds)-a['bounds']))<1e-6
   pol=G.polys[i]
   keys={f'{x}_{y}' for x in range(int(pol.bounds[0]//250),int(pol.bounds[2]//250)+1) for y in range(int(pol.bounds[1]//250),int(pol.bounds[3]//250)+1) if (pol&sh.box(x*250,y*250,(x+1)*250,(y+1)*250)).area>1e-7}
   if keys!=set(a['cells']):unmatched.append([i,list(keys.symmetric_difference(a['cells']))])
   s=edgecheck(bed,ss,TIN(up))
   if not l:allcaps[i]=g
   delta=sh.hausdorff_distance(g.boundary,allcaps[i].boundary)
   checks.append(dict(id=i,lod=l,campus=a['campus'],cells=len(a['cells']),triangles=len(t),bytes=len((OUT/a['path']).read_bytes()),pair_mm=round(delta*1000,4),**s))
   lanes.extend(test_lanes(i,l,g,down,base,ss,tests))
   scores.extend(benchmark(i,d,p,q,pts,ss,up,l,errs));solids[i,l]=base
 pairs=[]
 for l in [0,1]:
  ids=sorted(meta);a=[solids[i,l] for i in ids]
  tree=sh.STRtree(a)
  for j,k in zip(*tree.query(a,predicate='intersects')):
   if j>=k:continue
   clip=a[j]&a[k]
   if clip.area>.000001:pairs.append(dict(a=ids[j],b=ids[k],lod=l,overlap=clip.area,E=clip.centroid.x,N=clip.centroid.y))
 for file,rows in [('edges',checks),('scores',scores),('clearances',lanes),('overlaps',pairs)]:
  if rows:save(P/(file+'.csv'),csvbytes(rows))
 report=dict(inputs=pins,assets=len(checks),cell_mismatch=unmatched,partial=[(r['id'],r['lod']) for r in checks if max(r['gap_0'],r['gap_1'])>.002],floats=[r['id'] for r in checks if r['min_embed']<0],buried=[r['id'] for r in checks if r['min_exposed_H']<0],max_pair_mm=max(r['pair_mm'] for r in checks),passages=len(lanes),blocked=[r['id'] for r in lanes if r['intrusion']>.00001],scores={k:stats(v) for k,v in errs.items()},columns=['n','median_abs','mean_abs','p90','p95','max'])
 dump(P/'verification.json',report);print({k:v for k,v in report.items() if k!='inputs'})
if __name__=='__main__':verify()
