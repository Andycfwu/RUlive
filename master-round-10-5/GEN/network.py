"""Check graph and points against the exported solids, including the terminal disks."""
from support import *
from inspect_mesh import analyze,project,TIN
from shapely.ops import substring
WAY10=T/'r10-building-4/modeling/round-10/work/WAY/out'
KIT=T/'r10-site/modeling/round-10/work/KIT/out'
P=W/'proof'
def model(a,d):
 b=(OUT/a['path']).read_bytes();i=a['id'].split(':')[1]
 assert sha(b)==a['sha256'] and len(b)==a['bytes']
 t,up,down,cap=analyze(b,i)
 base=down[down[:,:,2].max(1)<d['grade']-.01]
 return t,up,down,cap,base,project(base)
def graph():
 g=data(WAY10/'graph.json');nodes={r['id']:[r['E'],r['N']] for r in g['nodes']}
 queries=[];records=[]
 for e in g['edges']:
  geom=sh.LineString([nodes[e['from']],nodes[e['to']]])
  queries.append(geom);records.append(('edge',e))
 for file,t in [('routes','route'),('entrances','marker')]:
  for f in data(WAY10/(file+'.geojson'))['features']:
   e=f['properties']
   queries.append(metric(f));records.append((t,e))
   if t=='marker' and e['node'] in nodes:
    queries.append(sh.Point(nodes[e['node']]));records.append(('terminal',e))
 return queries,records,g.get('stage')
def check():
 setup()
 assets=data(OUT/'assets.json');meta=data(OUT/'provenance.json')['buildings']
 queries,rec,stage=graph();tree=sh.STRtree(queries)
 from inspect_mesh import read
 finishes={a['cells'][0]:a for a in data(KIT/'assets.json') if a['lod']==1 and a['id'].endswith(':finish')}
 @lru_cache(5)
 def tile(k):
  a=finishes.get(k)
  if a:
   buf=fetch(KIT/a['path']);assert sha(buf)==a['sha256']
   return TIN(read(buf))
 obstacles=data(KIT/'obstacles.geojson')['features']
 obstacles_tree=sh.STRtree([metric(f) for f in obstacles])
 pin(WAY10/'checks.json')
 def block(area):
  return '|'.join(sorted(obstacles[k]['id'] for k in obstacles_tree.query(area,predicate='intersects')))
 rows=[];targets=[];associated=defaultdict(set)
 for j,(typ,e) in enumerate(rec):
  if typ in ('marker','terminal'):associated[e['buildingId']].add(j)
 for a in assets:
  i=a['id'].split(':')[1];d=meta[i]
  t,up,down,cap,floor,base=model(a,d)
  for j in sorted(set(tree.query(cap.buffer(3),predicate='intersects'))|associated[i]):
   q=queries[j];typ,e=rec[j]
   if typ in ('marker','terminal') and e['buildingId']!=i:continue
   clip=q&base;over=q&cap;delta=q.distance(base)
   if typ=='edge' and delta>.35 and over.is_empty:continue
   short=substring(q,0,max(q.length-.5,.0001)) if q.length>.5 else None
   rec1=dict(id=i,lod=a['lod'],type=typ,way=e['id'],status=e['status'],kind=e.get('kind'),cap_m=round(over.length,5),solid_m=round(clip.length,5),gap=round(delta,5),hit=not clip.is_empty,buffer_hit_m2=round((q.buffer(.35)&base).area,6),short_gap=round(short.distance(base),4) if short is not None else None,E=round(q.centroid.x,3),N=round(q.centroid.y,3))
   if typ in ('marker','terminal'):
    point=np.array(q.coords);g=sample.sample(*q.coords[0],lod=1)
    soffit=TIN(down).z(point)[0]
    surface=tile(g['key'])
    finish=surface.z(point)[0] if surface else None
    targets.append(dict(**rec1,obstacle_xy=block(q.buffer(.35)),kit_H=round(finish,4) if finish is not None and np.isfinite(finish) else None,ground=g['H'],source=g['source'],stacked=g['stacked'],under_H=round(soffit,4) if np.isfinite(soffit) else None,inside_solid=bool(not clip.is_empty)))
   else:
    examine=q.buffer(.35)&cap
    lower=high=None
    if examine.area>0 and (examine&base).area<.00001:
     _,lower,_=TIN(down).clip(examine)
     candidates=[TIN(s.t[s.tree.query(examine,predicate='intersects')]).clip(examine)[2] for _,s in surfaces(cap,a['cells'])]
     high=max([z for z in candidates if z is not None],default=None)
    rows.append(dict(**rec1,mode='full',min_soffit=lower,max_host=high,clearance=round(lower-high,3) if high and lower else None))
 for f,arr in [('graph',rows),('markers',targets)]:save(P/(f+'.csv'),csvbytes(arr))
 report=dict(inputs=pins,stage=stage,inventory=Counter(t for t,e in rec),surface='GEO and R8. Screens exclude door operation and obstacles.',markers=Counter((str(r['inside_solid'])) for r in targets if r['lod']==1 and r['type']=='marker'),terminals=Counter(str(r['inside_solid']) for r in targets if r['lod']==1 and r['type']=='terminal'),edge_hits=Counter(r['status'] for r in rows if r['type']=='edge' and r['lod']==1 and r['hit']),routes=[r for r in rows if r['type']=='route' and r['lod']==1])
 dump(P/'network.json',report);print({k:v for k,v in report.items() if k not in ('inputs','routes')})
if __name__=='__main__':check()
