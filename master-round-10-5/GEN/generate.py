"""Generate whole-building proxies for the current registry. No upstream writes."""
from support import *
from functools import lru_cache
from inspect_mesh import analyze
R=M/'master-round-9/GEN'
anchors=['4160','3834','3133','6290','8320']
profiles={'4146','4147','4153','4160','4176','4177','4178','4179','4181'}
def reservations():
 b=fetch(M/'master-round-8/assets/Livingston.glb')
 assert sha(b)==data(M/'master-round-8/assets/assembly.json')['sha256']==data(GEO/'r8.json')['sha256']
 d,get=dec(b)
 assert all(any(n['name']==r['inclusion_reason'] for n in d['nodes']) for r in catalog.values() if r['role']=='protected')
 custom.clear()
 for i in ('4146','4177','4178','4181'):custom[i]=[]
 global tower
 tower=[]
 for n in d['nodes']:
  s=n['name']
  if s not in ['RUL_TILLETT_R02','RUL_TILLETT_R06','RUL_TILLETT_R07','RUL_TILLETT_Underside','RUL_B_Mass_B_Garden_lintel_1','RUL_B_Mass_B_Joyce_Kilmer_lintel_2']:continue
  assert not {'matrix','scale','rotation'}&n.keys()
  ts=[]
  for pr in d['meshes'][n['mesh']]['primitives']:
   v=enh(get(pr['attributes']['POSITION']).astype(float)+n.get('translation',[0,0,0]))
   ts.extend(v[get(pr['indices']).reshape(-1,3)] if 'indices' in pr else v.reshape(-1,3,3))
  t=np.array(ts);v=sh.polygons(t[:,:,:2]);u=sh.union_all(v[sh.area(v)>.001],grid_size=.005)
  i='4146' if 'TILLETT' in s else '4178'
  if s.startswith('RUL_TILLETT_R'):
   roof=u.convex_hull.simplify(.05) if s.endswith(('06','07')) else u.simplify(.02)
   tower.append((roof,None,(round(float(t[:,:,2].max()),3),'roof')))
   continue
  for p in sh.get_parts(u):
   if p.area>1:custom[i].append((p.simplify(.05).buffer(.08,join_style='mitre'),round(float(t[:,:,2].min()),2),None))
 O,B=frame('4179')
 def zone(rect):return sh.transform(sh.box(*rect),lambda a:a@B+O)
 for a,b in [(-100.2,-84.1),(-74.45,-65.35)]:
  custom['4177'].append((zone((-145,a,-100,b)),39.85,None))
 ring=np.loadtxt(M/'research/livingston/4181/measurements/footprint.csv',delimiter=',',skiprows=1,usecols=(2,3))
 O=ring[2];u=(ring[1]-O)/np.linalg.norm(ring[1]-O);B=np.array([u,[-u[1],u[0]]])
 custom['4181']=[(zone((-1,-1,59.35,45)),54.94,None),(zone((79.35,-1,89,23)),40.61,None),(zone((31.46,64.8,36,106)),42.26,None)]
 assert all(custom.values())
 tower.sort(key=lambda layer:layer[2][0])
 assert len(tower)==3
 for i in ('4158','3893','8433'):
  rect=np.array(polys[i].minimum_rotated_rectangle.exterior.coords)
  O=rect[0];v=np.diff(rect[:3],axis=0);u=v[np.argmax(np.linalg.norm(v,axis=1))];u/=np.linalg.norm(u)
  B=np.array([u,[-u[1],u[0]]])
  def add(box,h):custom.setdefault(i,[]).append((zone(box),h,None))
  if i=='4158':
   assert u[0]>.79
   add((5.9,-33.3,70.7,-22.75),42.)
  if i=='3893':
   assert u[0]<-.47
   add((-1,-4.1,71.8,1),35.12)
   add((-1,-28,60.5,-20.8),35.12)
  if i=='8433':
   # Direct class 2 returns at both long sides. Avoid claiming deck levels or openings.
   assert u[0]<-.5
   for box in [(-1,-4.2,106,1),(-1,-38,106,-33.0),(-1,-38,4.8,1),(100,-38,106,1)]:
    add(box,30.98)  # inferred 0.41 m below the low return band
 from profiles import roof_layers
 roof_layers['4146']=[(polys['4146'].buffer(2),None,(44.166,'roof'))]+tower
def inputs():
 global catalog,polys,cells,refs,ht,wall,prior,survey,training,removed
 setup()
 catalog=db(REG/'catalog.csv');ht=db(GEO/'heights.csv');wall=db(GEO/'wall-support.csv')
 survey={v['id']:v for v in data(GEO/'height-evidence.json')['profiles']}
 removed=[v for v in table(REG/'delta.csv') if v['status']=='removed_from_updated']
 prior=data(R/'out/provenance.json')['buildings']
 polys={f['id']:metric(f) for f in data(REG/'buildings.geojson')['features']}
 assert set(ht)==set(catalog)==set(polys)==set(survey)
 refs=defaultdict(list);cells={}
 for c in data(REG/'cells.json')['cells']:
  cells[c['key']]=c
  for i in c['ids']:refs[i].append(c['key'])
 assert set(refs)==set(polys)
 for path in [REG/'exceptions.csv',REG/'provenance.json',REG.parent/'overlaps.csv',M/'research/livingston/4181/measurements/footprint.csv',M/'modeling/business-school/round-3/src/frame.py',M/'modeling/business-school/round-3/src/build.py',M/'modeling/apartments-a/round-4/src/build.py',M/'phase-1a/results/roof_sections.csv',GEO/'contacts.csv',GEO.parent/'cache/observations.json',reserve,LS/'footprint.csv',LS/'levels.csv',REF/'footprint.csv',R/'generate.py',R/'mesh.py',R/'roofs.py',R/'out/assets.json',*[WAY/'input'/(k+s) for k in ('busch','college-avenue') for s in ('.json','.osm.json')]]:pin(path)
 training={i:float(v['roof_m'])-float(v['ground_m']) for i,v in ht.items() if v['roof_m'] and v['ground_m'] and catalog[i]['role']!='hold'}
 reservations()
def estimate(i,area):
 # Analogues use only source heights, never predicted heights or campus labels.
 from math import log
 def score(j):
  return abs(log(polys[j].area/area))+(catalog[j]['category']!=catalog[i]['category'])*.85
 ids=sorted((j for j in training if j!=i),key=lambda j:(score(j),j))[:7]
 return ids,round(float(np.median([training[j] for j in ids])),3)
def plan(i):
 r=catalog[i];p=envelope(i,polys[i]);keys=refs[i];h=ht[i]
 assert p.is_valid and h['ground_m'] and re.fullmatch(r'[0-9]+(?:[.][0-9]+)?',i)
 g=float(h['ground_m']);lo=float(wall[i]['min_H']);hi=float(wall[i]['max_H'])
 q,_,_=returns(keys,p)
 train=q[~held(q)]
 method='GEO';ids=[]
 if h['roof_m']:z=float(h['roof_m'])
 elif i=='8433':
  z=round(float(np.quantile(train[:,2],.8)),3);method='deck upper return proxy'
 else:
  ids,height=estimate(i,p.area);z=round(max(g+height,hi+2.4),3);method='inferred analogues'
 d=dict(grade=g,base=min(lo,g)-10,roof=z,raster_high=hi,roof_rule='GEO heights' if h['roof_m'] else method,analogs=ids,fit=dict(form='flat'),source=h['source'],cells=keys,observations=len(q),test_cells=int(held(q).sum()))
 if i in ['8794','8439']:
  d['fit']=prior[i]['fit'];assert d['fit']['form']=='patches'
 elif i=='8433':
  d['fit']=roofs.stepped(p,q,d)
 elif i in ['4177','4178']:
  o,B=frame('4179')
  blocks=[([-150,-180,-90,-74.45],54.172),([-129.1,-84.1,-115.65,-74.45],63.844)] if i=='4177' else [([-60,-7,55,9.85],55.038),([35,9.85,55,60],48.506)]
  d['fit']=dict(form='patches',axis=B.tolist(),origin=o.tolist(),parts=blocks)
 elif i not in profiles and h['roof_m']:
  if i in prior and prior[i].get('fit',{}).get('form')!='flat' and 'fit' in prior[i]:d['fit']=prior[i]['fit']
  else:d['fit']=roofs.fit(p,train,d)
 if i=='8433':
  # Exterior reservation only, no interior storey or access assignments.
  d['deck']=True
  assert min(h for _,h in d['fit']['parts'])>30.98
  d['inferred_underside_H']=30.98
 return p,d
def coverage(records,manifest):
 res={}
 for k in [*centers,None,'total']:
  group=[v for v in records if k=='total' or v['campus']==k]
  ids=[v['id'] for v in group if v['status']=='generated']
  area=sh.union_all([envelope(i,polys[i]) for i in ids]).area
  res[k or 'unassigned']=dict(records=len(group),eligible=sum(v['role']=='eligible' for v in group),protected=sum(v['role']=='protected' for v in group),generated=len(ids),withheld=len(group)-len(ids),mesh_validated=sum(v['validated'] for v in group),cells=len({c for i in ids for c in refs[i]}),footprint_union_m2=round(area,3),bytes=[sum(a['bytes'] for a in manifest if a['lod']==l and (k=='total' or a['campus']==k)) for l in (0,1)])
 return res
def export(pilot=False,only=None):
 start=time.perf_counter();inputs();ready=time.perf_counter()
 contacts=[];exc=[];allrows=[];manifest=[];meta={};pending={}
 if only:
  old=data_untracked(OUT/'provenance.json')
  assert all(sha(Path(path).read_bytes())==h for path,h in old['inputs'].items()),'Full refresh required'
  assert only in old['buildings']
  manifest=[r for r in data_untracked(OUT/'assets.json') if r['id']!='building:'+only]
  meta=old['buildings']
  contacts=[r for r in readcsv((OUT/'contacts.csv').read_bytes()) if r['id']!=only]
 for i,r in sorted(catalog.items(),key=lambda v:(v[1]['owner_cell'],v[0])):
  role=r['role'];campus=r['campus'] or None
  row=dict(id=i,campus=campus,name=r['name'],role=role,status='held',validated=False)
  allrows.append(row)
  if role=='hold':continue
  if pilot and i not in prior and role!='protected':row['status']='pending';continue
  if not only or i==only:
   p,d=plan(i)
   obj=Foundation(p,refs[i],d)
   pairs=[]
   for lod in [0,1]:
    b=build(i,r,p,d,lod,obj)
    t,up,down,cap=analyze(b,i)
    gap=sh.hausdorff_distance(p.boundary,cap.boundary)
    assert gap<.006,(i,gap)
    assert sum(len(a.interiors) for a in sh.get_parts(cap))==sum(len(a.interiors) for a in sh.get_parts(p)) and len(sh.get_parts(cap))==len(sh.get_parts(p)),i
    path=f'buildings/{i}-{lod}.glb'
    a=dict(id='building:'+i,campus=campus,campuses=[campus] if campus else [],cells=refs[i],kind='building',lod=lod,path=path,bytes=len(b),sha256=sha(b),bounds=list(cap.bounds),confidence='inferred')
    pending[path]=b;manifest.append(a)
    contacts.append(dict(id=i,lod=lod,campus=campus,grade_H=d['grade'],roof_H=d['roof'],roof_rule=d['roof_rule'],**obj.report,roof_min=round(float(up[:,:,2].min()),4),roof_max=round(float(up[:,:,2].max()),4),triangles=len(t),outline_mm=round(1000*gap,4)))
   meta[i]=dict(**d,campus=campus,role=role,root=r['inclusion_reason'] if role=='protected' else None,excluded_area=round(polys[i].area-p.area,4),confidence='inferred')
  row.update(status='generated',validated=True)
 elapsed=time.perf_counter()-ready
 for r in allrows:
  i=r['id'];d=meta.get(i,{})
  flags=survey[i]['flags']
  exc.append(dict(id=i,campus=r['campus'],status=r['status'],reason=catalog[i]['inclusion_reason'] if not d else d['roof_rule'],grade_H=d.get('grade'),roof_H=d.get('roof'),relief_m=round(d['roof']-d['grade'],3) if d else None,flags=' | '.join(flags),root=d.get('root')))
 for v in removed:exc.append(dict(id=v['id'],campus=None,status='archived',reason=v['status']))
 manifest.sort(key=lambda v:(v['id'],v['lod']));contacts.sort(key=lambda v:(v['id'],int(v['lod'])))
 assert len(manifest)==len({(a['id'],a['lod']) for a in manifest})==2*len(meta)
 for path,b in pending.items():save(OUT/path,b)
 if only:pins.update(old['inputs'])
 cov=coverage(allrows,manifest)
 sources=dict(inputs=pins,buildings=meta,dates='Rutgers layer 22 edited 2026-07-28. USGS 3DEP 2023-04-18 to 2025-04-09. GEO tile sources and class dates in sibling provenance. R8 protected finishes. WAY cached Rutgers walks and © OpenStreetMap contributors ODbL https://www.openstreetmap.org/copyright 2026-12-20.',frame='EPSG:6526 E,N + NAVD88 H. XYZ=(E-155235,H-35,187849-N)',notes='Inferred proxies. No measured windows, public doors, routes or accessibility. Deck levels unresolved. Sidecar contacts give actual sloping base heights. Base parameter is an internal construction sentinel.')
 save(OUT/'contacts.csv',csvbytes(contacts));save(OUT/'exceptions.csv',csvbytes(exc))
 dump(OUT/'coverage.json',dict(by_campus=cov,archived=len(removed),status='pilot' if pilot else 'generated',area='union of full intended footprint polygons after 4176 bridge exclusion, square metres',date='2026-12-20',pending='See proof for KIT and WAY screens. Served checks pending.'))
 dump(OUT/'provenance.json',sources);dump(OUT/'assets.json',manifest)
 print(dict(files=len(pending),seconds=elapsed,total=time.perf_counter()-start,manifest=sha((OUT/'assets.json').read_bytes()),counts=cov['total']),flush=True)
def data_untracked(path):return json.loads(path.read_bytes())
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--pilot',action='store_true');ap.add_argument('--id')
 a=ap.parse_args();export(a.pilot,a.id)
