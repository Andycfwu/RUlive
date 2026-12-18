"""Check the exported master in EPSG 6526 and NAVD88 metres, excluding the datum."""
import csv,json,sys,os
from pathlib import Path
import numpy as np,shapely as sh
os.chdir(Path(__file__).resolve().parents[2])
sys.path.insert(0,'master-round-7-plaza/tools')
from surface_read import load,c,s
root=Path('master-round-7-combined/assets')
src=json.loads((root.parent/'inputs.json').read_text())['models']
def read(file):
 with open(file) as stream:return list(csv.DictReader(stream))
def rows(k,name):return read(Path('modeling')/src['RUL_'+k][1]/(name+'.csv'))
def loc(q):return np.array([float(q['E']),float(q['N'])])
def grid(t):return t@np.array([[c,-s],[s,c]])+[155300,187845]
def terrain(n):
 return n.startswith(('Terrain /','Paths /','Streets /','Facade C / Passage','Facade B / Passage','Site7 /','Commons /')) and not any(k in n for k in ('Datum','Shelter','Furnishings','Seating','Lights','Planting7')) and not n.endswith('Planting')
def triangles(fn,accept):
 for n,m,t in load(root/fn,accept):
  t[:,:,:2]=grid(t[:,:,:2])
  yield n,t
class Surface:
 def __init__(self,ts):
  self.t=np.concatenate([a for _,a in ts])
  self.names=np.concatenate([np.full(len(a),n,dtype=object) for n,a in ts])
  ok=np.abs(np.linalg.det(self.t[:,:2,:2]-self.t[:,2:,:2]))>1e-8
  self.t=self.t[ok];self.names=self.names[ok]
  self.polys=sh.polygons(self.t[:,:,:2])
  self.tree=sh.STRtree(self.polys)
  self.slope=np.linalg.solve(self.t[:,:2,:2]-self.t[:,2:,:2],self.t[:,:2,2:]-self.t[:,2:,2:])[:,:,0]
 def sample(self,q):
  f=self.tree.query(sh.Point(q),predicate='intersects')
  if not len(f):return np.nan,'missing'
  h=self.t[f,2,2]+((q-self.t[f,2,:2])*self.slope[f]).sum(1)
  j=np.argmax(h);return h[j],self.names[f[j]]
def sightlines():
 # First surface on each acquisition line, including the other buildings and landscaping.
 rays=rows('LSH','sightlines')
 data={}
 for n,t in triangles('Livingston.glb',lambda n: not n.startswith('Trees review /')):
  mask=((t[:,:,2].min(1)<=38.39)&(t[:,:,2].max(1)>=38.39)&
        (t[:,:,0].max(1)>155450)&(t[:,:,0].min(1)<155550)&
        (t[:,:,1].max(1)>187370)&(t[:,:,1].min(1)<187555))
  if not np.any(mask):continue
  a,b,d=t[mask].transpose(1,0,2);e=b-a;f=d-a
  for r in rays:
   p=np.array([float(r['fromE']),float(r['fromN']),38.39])
   v=np.array([float(r['edgeE']),float(r['edgeN']),38.39])-p
   L=np.linalg.norm(v);v/=L
   h=np.cross(v,f);det=(h*e).sum(1);good=abs(det)>1e-10
   k=p-a;g=np.cross(k,e);den=np.where(good,det,1)
   u=(k*h).sum(1)/den;w=(g@v)/den;dist=(g*f).sum(1)/den
   hits=dist[good&(u>=0)&(w>=0)&(u+w<=1)&(dist>=0)&(dist<=L+12)]
   if hits.size:
    record=data.setdefault(r['cue'],{})
    kind='Lucy Stone' if n.startswith('RUL_LSH') else 'surroundings'
    prior=record.get(kind,{}).get('distance_m',np.inf)
    if hits.min()<prior:record[kind]=dict(distance_m=round(hits.min(),5),mesh=n)
 for r in rays:data.setdefault(r['cue'],{})['reference']=r['hit_H38.39']
 return data

def run(carr_approach=False):
 ground=[];flags=[];canopies=[]
 for n,t in triangles('Livingston.glb',lambda n:terrain(n) or n.startswith(('RUL_BECK_LandingNE','RUL_CARR_F006_Flags','Trees / Crowns'))):
  if n.startswith('Trees'):canopies.append(t)
  else:(ground if terrain(n) else flags).append((n,t))
 g=Surface(ground);both=Surface(ground+flags);report=[];results={}
 def record(group,name,q,ref,surf=g):
  h,n=surf.sample(q)
  assert np.isfinite(h),(group,name,q)
  delta=round((float(ref)-h)*1000,3)
  report.append([group,name,*np.round(q,6),ref,round(h,6),delta,n])
  return delta
 for r in read('master-round-7-plaza/assets/checks.csv'):
  record('Plaza '+r['group'],r['point'],loc(r),r['export_H'],both)
 for k,f,key,ref in [('LSC','contacts','name','tested_H'),('LSC','apron','name','master_H'),('DIN','master-check','control','target_H'),('DIN','club-group','axis','sill_H'),('CARR','baseline','control','R2_edge_H'),('LSH','contacts','id','H'),('TILLETT','feet','support','toe_H'),('TILLETT','new-contacts','mesh','underside_H'),('RBS','expanded','id','H6')]:
  for r in rows(k,f):
   group=k+' '+f
   if k=='LSH':group+=' '+r['feature']
   if f=='new-contacts':group+=' posts' if r[key]=='WalkPosts' else ' doors'
   record(group,r[key],loc(r),r[ref])
 # The shop sill slopes toward the walk. Sample the actual outer edge of each top facet.
 retail=[(n,t) for n,m,t in load(root/'Livingston.glb',lambda n:n.startswith('RUL_A_Retail_')) if m=='RUL_A_Base']
 for r in rows('A','bays'):
  if not r['door_axis_m']:continue
  outward=np.array([float(r['outward_u']),float(r['outward_v'])])
  q=np.array([float(r['door_E']),float(r['door_N'])])
  center=(q-[155300,187845])@np.array([[c,s],[-s,c]])+.34*outward
  half=.535 if r['bay']=='N08' else .93
  extent=0
  for n,t in retail:
   if n!='RUL_A_Retail_'+r['bay'][0]:continue
   d=t[:,:,:2]-center
   valid=(abs(d@[-outward[1],outward[0]])<half+.001)&(abs(t[:,:,2]-float(r['threshold_NAVD88']))<.04)
   for tr in t[valid.all(1)]:
    lip=tr[abs((tr[:,:2]-center)@outward-.133)<.0001]
    if len(lip)!=2:continue
    extent+=np.linalg.norm(lip[0,:2]-lip[1,:2])
    for pt in np.linspace(*lip,11):
     assert record('A outer lip',r['bay'],grid(pt[:2]),pt[2])>3.
  assert abs(extent-2*half)<.001,(r['bay'],extent)
 for r in rows('A','paving'):record('A paving',r['strip'],loc(r),r['match_NAVD88'])
 for r in rows('C','contact'):
  q=grid([float(r['u']),float(r['v'])])
  record('C bottom '+r['door'],r['side'],q,r['bottom'])
 for r in rows('B','thresholds'):
  record('B frontage',r['pair']+' '+r['station'],grid([float(r['u_m']),float(r['v_m'])]),r['lip_grade_m'])
 for k in ['DIN','LSC']:
  for r in rows(k,'stations'):
   if float(r.get('outward_m',r.get('outward')))==0:
    record(k+' doors',r.get('entry',r.get('name'))+' '+r['axis'],loc(r),r.get('sill_H',r.get('trial_H')))
 for r in rows('BECK','ties'):
  if r['control'] in ('seat','low seat'):record('BECK '+r['control'],r['station_from_second_vertex'],loc(r),r['H'])
 for r in rows('C','host-edges'):
  street=r['cut'].startswith('street');x=float(r['cross_station'])
  q=np.array([x,9.95] if street else [98.08,x]);off=np.array([0,.01] if street else [.01,0])
  h,_=g.sample(grid(q-off));record('C '+r['cut'],x,grid(q+off),round(h,6))
 # Check the F020 crown against the facade line including intersections at the roof.
 p=np.array([155102.385877,187599.729426]);u=np.array([17.299857,-12.623864]);L=np.linalg.norm(u);u/=L
 crown=np.concatenate(canopies);crown[:,:,:2]=(crown[:,:,:2]-p)@np.array([u,[-u[1],u[0]]]).T
 q=crown[(crown[:,:,0].max(1)>0)&(crown[:,:,0].min(1)<L)&(crown[:,:,1].min(1)<3)&(crown[:,:,1].max(1)>-1)]
 def clip(q):
  for x,y in zip(q,np.roll(q,-1,axis=0)):
   if x[2]<=44.123:yield x
   if (x[2]<=44.123)!=(y[2]<=44.123):yield x+(y-x)*(44.123-x[2])/(y[2]-x[2])
 results['crown_min_m']=min(x[1] for t in q for x in clip(t) if 0<=x[0]<=L)
 assert results['crown_min_m']>0
 # Intersect projected overhead triangles with ground in the central crossing strip.
 p=read('research/livingston/4176/measurements/footprint.csv');o=(loc(p[0])+loc(p[53]))/2
 a=np.radians(36);R=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
 strip=sh.Polygon(np.array([[-8,-18.5],[8,-18.5],[8,-9],[-8,-9]])@R+o)
 ix=g.tree.query(strip,predicate='intersects')
 union=sh.union_all(sh.intersection(g.polys[ix],strip))
 assert abs(union.area-152)<1e-5
 b=Surface([(n,t[t[:,:,2].min(1)>38]) for n,t in triangles('Bridge-study.glb',lambda n:True)])
 j=b.tree.query(strip,predicate='intersects')
 poly=sh.intersection(b.polys[j],strip)
 jj,ii=g.tree.query(poly,predicate='intersects')
 xy,idx=sh.get_coordinates(sh.intersection(g.polys[ii],poly[jj]),return_index=True)
 def z(s,k):return s.t[k,2,2]+((xy-s.t[k,2,:2])*s.slope[k]).sum(1)
 gap=z(b,j[jj[idx]])-z(g,ii[idx])
 results['bridge']={'ground_m2':round(union.area,5),'lower_m':round(b.t[j,:,2].min()-g.t[ix,:,2].max(),6),'same_xy_m':round(gap.min(),6),'tests':len(gap)}
 for r in rows('BRIDGE','grid'):record('Bridge grid',' '.join([r['U'],r['V']]),loc(r),r['H_ground'])
 for name in dict.fromkeys(r[0] for r in report):
  v=[r[6] for r in report if r[0]==name]
  results[name]=[len(v),min(v),max(v)]
  assert np.isfinite(v).all()
 for name in ['Bridge grid','RBS expanded','LSC contacts','LSC apron','DIN master-check','DIN club-group','B frontage','Plaza placement','Plaza tier']:
  assert max(map(abs,results[name][1:]))<.01,name
 assert results['bridge']['lower_m']>=3.945 and results['bridge']['same_xy_m']>=3.967
 # The historical reference locations include Carr's former furniture positions
 # and the two outer corners that the new approach intentionally regrades.
 prior=[r for r in report if r[0]=='Plaza prior' and abs(r[6])>1]
 if carr_approach:
  assert sorted(r[1] for r in prior)==sorted(['Furniture carr bench']*2+[
   'Carr arcade arcade_0','Carr arcade arcade_4','Furniture carr pole light']),prior
  assert max(map(abs,results['CARR baseline'][1:]))<.02
 else:
  assert len(prior)==2
 assert sum(r[0]=='LSC doors' and r[1].startswith('patio_') and abs(r[6])<.01 for r in report)==6
 results['sightlines']=sightlines()
 print(json.dumps(results,indent=1))
 with (root/'contacts.csv').open('w') as f:
  w=csv.writer(f);w.writerow(['group','control','E','N','reference_H','combined_H','reference_minus_combined_mm','mesh']);w.writerows(report)
 (root/'checks.json').write_text(json.dumps(results,indent=2))
if __name__=='__main__':run()
