from common import *
import ast
ids=[4160,4176,4147,4146,4153,4145,4181,4177,4178,4179,4152,4154]
m=ast.parse((pack/'field_maps.py').read_text())
shots={}
for line in m.body:
 if isinstance(line,ast.Assign) and getattr(line.targets[0],'id','')=='shots':shots.update(ast.literal_eval(line.value))
 if isinstance(line,ast.Expr) and isinstance(line.value,ast.Call) and getattr(line.value.func,'attr','')=='update':shots.update(ast.literal_eval(line.value.args[0]))
def polygon(g):
 return [[(round(x-155000,2),round(y-187000,2)) for x,y in r.coords] for r in [g.exterior,*g.interiors]]
def parts(g):return [polygon(t) for t in sh.get_parts(g) if t.geom_type=='Polygon']
markers={}
for k in ids:
 p=polys[k]
 print(k,np.round(np.array(p.bounds)-[155000,187000]*2),end=' ')
 markers[k]=[]
 for f,bearing,label in shots[k]:
  v=rings[k][0];j=int(f);q=v[j]+(v[j+1]-v[j])*(f-j)-[155000,187000]
  markers[k].append([*q,bearing]);print(np.round(q).astype(int),end=' ')
 print()
def rd(row):return [float(row[p])-u for p,u in zip(['camera_E','camera_N','target_E','target_N'],[155000,187000]*2)]
till={r['priority']:rd(r) for r in read(root/'modeling/tillett-hall/round-3/cameras-field.csv')}
data=dict(buildings={int(k):parts(p) for k,p in polys.items() if p.intersects(sh.box(154865,187200,155990,188160))},walk=parts(walk.simplify(.18)),park=parts(park),roads=parts(sh.union_all([g.buffer(4) for _,g in roads])),marks=markers,till=till)
(here/'build/maps.json').write_text(json.dumps(data,default=float))
