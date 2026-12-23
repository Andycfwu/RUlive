"""Round 10 REG + GEO -> per-building uncompressed GLBs. No external writers."""
import csv,hashlib,json,io,os,re,time,argparse
from pathlib import Path
from collections import Counter
import numpy as np, shapely as sh, rasterio
from pyproj import Transformer
import roofs
from mesh import compile_mesh,dec,enh,encode
W=Path(__file__).resolve().parent
M=W.parents[1]
T=M.parent/'RUlive-worktrees'
REG=T/'r10-building-3/modeling/round-10/work/REG/out'
GEO=T/'r10-ground/modeling/round-10/work/GEO/out'
OUT=W/'out'
WAY=T/'r9-building-4/modeling/round-9/work/WAY'
LS=M/'research/livingston/4153/measurements'
reserve=M/'modeling/lucy-stone-hall/round-2/reserve.csv'
masks={'3133':('college-avenue',972908904,2.25),'3834':('busch',470377144,2.05),'7537':('busch',1223536970,1.8)}
manual={'4160','4147','4179','4153','4176','3893',*masks}
def rutgers_strip(k,p):
 data=json.loads((WAY/'input'/f'{k}.json').read_bytes())
 assert data['crs']['properties']['name']=='EPSG:6526'
 walks=sh.union_all([sh.make_valid(sh.geometry.shape(f['geometry'])) for f in data['features']])
 # Eliminate thin outline registration slivers, retain the mapped passage body.
 return (walks&p).buffer(-.60).buffer(.60)
def east_strip():
 u=np.array([5.59,8.59]);u=u/np.linalg.norm(u)
 return sh.transform(sh.box(-.45,-.6,11.,2.42),lambda xy:xy@np.array([u,[-u[1],u[0]]])+[153336.37,187714.95])
def corridor(id):
 k,idx,w=masks[id]
 elements=json.loads((WAY/'input'/f'{k}.osm.json').read_bytes())['elements']
 pts={e['id']:tf.transform(e['lon'],e['lat']) for e in elements if e['type']=='node'}
 way=next(e for e in elements if e['id']==idx and e['type']=='way')
 return sh.LineString([pts[n] for n in way['nodes']]),w
def bridge_cut():
 origin,B=frame('4176')
 return sh.transform(sh.box(-2.65,-24.39,2.65,1),lambda p:p@B+origin)
def envelope(id,p):
 return p-bridge_cut() if id=='4176' else p
REF=M/'modeling/student-center/round-6'
centers={'livingston':(155320,187650),'busch':(153490,187620),'college-avenue':(154050,185320),'cook':(155820,182710),'douglass':(155370,183330)}
tf=Transformer.from_crs(4326,6526,always_xy=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def save(p,b):
 p=Path(p);assert W in p.resolve().parents
 p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_name('.'+p.name+'.'+str(os.getpid()))
 tmp.write_bytes(b);tmp.replace(p)
def csvbytes(records):
 f=io.StringIO();w=csv.DictWriter(f,list(records[0]));w.writeheader();w.writerows(records);return f.getvalue().encode()
def readcsv(b):return list(csv.DictReader(io.StringIO(b.decode())))
def metric(f):return sh.transform(sh.geometry.shape(f['geometry']),tf.transform,interleaved=False)
def frame(id):
 if id=='4176':
  t=np.deg2rad(-36);c,s=np.cos(t),np.sin(t)
  return np.array([155280.817055,187623.316362]),np.array([[c,s],[-s,c]])
 if id=='4160':
  pts=readcsv((REF/'footprint.csv').read_bytes())
  uv=np.array([[r[k] for k in ('U','V')] for r in pts],float)
  xy=np.array([[r[k] for k in ('E','N')] for r in pts],float)
  A=np.linalg.lstsq(np.c_[uv,np.ones(len(uv))],xy,rcond=None)[0]
  assert abs(np.c_[uv,np.ones(len(uv))]@A-xy).max()<1e-5
  return A[2],A[:2]
 if id=='4179':
  a=np.deg2rad(36.4);c,s=np.cos(a),np.sin(a)
  return np.array([155300,187845]),np.array([[c,-s],[s,c]])
 if id=='4147':
  u=np.array([-0.80713869,0.59036187]);return np.array([155335.961375,187534.671170]),np.array([u,[u[1],-u[0]]])
custom={};roof_layers={}
def layers(id,lod,poly,dim):
 layers=[]
 if id in masks:
  line,w=corridor(id)
  region=line.buffer(w,cap_style='square',join_style='mitre')
  if id=='3133':
   # Disagreeing traces. Keep a single provisional void encompassing both.
   strip=rutgers_strip('college-avenue',poly)
   assert 80<strip.area<90
   region=sh.union_all([region,strip.minimum_rotated_rectangle.buffer(.18,join_style='mitre')]).convex_hull
  # Inferred vertical reserve only, never a public clearance claim.
  h=min(dim['roof']-.55,max(dim['grade'],dim['raster_high'] or dim['grade'])+3.6)
  layers.append((region,h,None))
 if id=='3893':
  # Follows Rutgers walk and direct ground under the SE projection only.
  layers.append((east_strip(),35.12,None))
 if id=='4153':
  if lod:
   # Transfer the measured zone boundaries to the current matching REG vertex set.
   scan=np.array([[r['E'],r['N']] for r in readcsv((LS/'footprint.csv').read_bytes())[:-1]],float)
   coords=sh.get_coordinates(poly)
   distance=np.linalg.norm(scan[:,None]-coords[None,:],axis=2)
   assert distance.min(1).max()<.03
   v=coords[distance.argmin(1)]
   ht={r['id']:float(r['H_NAVD88']) for r in readcsv((LS/'levels.csv').read_bytes())}
   for patch,seq in [('R01',v[50:110]),('R02',np.vstack([v[19:30],v[48:51],v[109:113]])),('R03',np.vstack([v[112:],v[:20]])),('R05',v[29:49]),('R04',v[92:103]),('R07',v[60:68]),('R08',v[75:87])]:
    layers.append((sh.Polygon(seq),None,(ht[patch],'roof')))
   layers.append((sh.Polygon([*v[89:93],v[102],v[103],[155519.8,187384.35],[155524.36,187383.8],[155524.62,187375.2]]),None,(ht['R04'],'roof')))
   crown=sh.Polygon([*v[123:128],[155444.4,187545.8],[155453,187546.7],[155462.6,187537.05],[155463.6,187527.7],[155457.7,187519.67]])
   layers.append((crown,None,(ht['R06'],'roof')))
  reserves=readcsv(reserve.read_bytes())
  for key in ('Neck','Loop','Undercroft','Brick','Light','Side'):
   outline=sh.Polygon([(float(r['E']),float(r['N'])) for r in reserves if r['study']==key])
   layers.append((outline,39.79,None))
 if id in ['4147','4160','4179','4176']:
  O,B=frame(id)
  def add(x,y,X,Y,under=None,top=None,mat='roof'):
   zone=sh.transform(sh.box(x,y,X,Y),lambda p:p@B+O)
   layers.append((zone,under,(top,mat) if top is not None else None))
  if id=='4176':
   add(-25,-27.81,-8.26,-21,39.24)
   add(26.52,-45.36,33,-37.25,39.27)
   if lod:
    add(-50,-120,36,0,top=44.08)
    add(-40,-95.52,0,-27.81,top=lambda p:48.2425+.12274325*(p[0]-155235)-.09054136*(p[1]-187580),mat='green')
    add(-30,-72.74,-10.95,-62.98,top=51.773)
    add(11.32,-120,33,-37.38,top=39.749)
    add(26.52,-45.36,33,-37.25,top=44.08)
    add(-25,-27.81,-8.26,-21,top=39.88)
  if id=='4147':
   add(-1,-7.103,43,2,40.15)
   if lod:
    for s in (.62,14.42,28.13,41.665):
     for l,r in [(-.72,-.222),(.222,.72)]:add(s+l,-1.28,s+r,1,dim['base'])
  if id=='4179':
   add(82,29.6,103,37.2,40.53);add(151.5,-14,160.05,14,41.54);add(151.5,-14,160.05,1.05,44.81)
   if lod:
    add(75,-20,193,9.92,top=55.041)
    add(80,9.87,105,65,top=48.515)
    add(167.65,-12,182.35,11,top=61.539)
  if id=='4160':
   # Keep the arcade, open forecourt and street brow clear below their upper envelope.
   add(56.4,7.6,60,25.2,40.84)
   add(35,98.7,47,110,39.47,40.20,'red')
   add(37,96.7,62,98.7,40.6)
   add(38.85,96.7,44.30,98.7,39.47)
   if lod:
    for rect in [(-5,46.7,30,115),(30,24,48.6,115),(48.6,42,90,115),(27,-2,60,10),(54,8,60,25.4)]:
     add(*rect,top=41.04)
    add(35,98.7,47,110,39.47,40.20,'red')
    add(20,49,23.88,83,top=39.82)
    for v,stop in [(35.4,48.25),(50.5,69.7),(65.5,67.8),(80,64.8)]:
     add(31,v-1.9,stop,v+1.9,top=41.79,mat='trim')
    add(4,33,14,37,top=47.48,mat='trim')
    add(35.4,86,46.4,98.7,top=lambda p:46.58-.265*(((p-O)@B.T)[0]-35.4),mat='green')
    add(0,0,13.2,13,top=lambda p:49.05-.225*((p-O)@B.T)[1],mat='green')
    start=np.array([69.3,19.6]);along=np.array([9.1,8.7]);along/=np.linalg.norm(along)
    into=np.array([-along[1],along[0]])
    patch=sh.transform(sh.box(0,0,12.25,11.5),lambda p:(start+p@np.array([along,into]))@B+O)
    layers.append((patch,None,(lambda p:48.819-.27148*(((p-O)@B.T-start)@into),'green')))
 layers+=custom.get(id,[])
 if lod:layers+=roof_layers.get(id,[])
 if lod:layers+=roofs.zones(dim.get('fit',{'form':'flat'}))
 return layers

def build(id,record,poly,d,lod,foundation=None):
 family='ribbon' if any(s in record['name'] for s in ['Parking Deck','Engineering','Laboratory','Gym']) else 'stone' if any(s in record['name'] for s in ['Center','Library','Theater']) else 'brick'
 if id in ['4147','4145']:family='brick'
 if id=='4160':family='ribbon'
 return compile_mesh(id,lod,poly,layers(id,lod,poly,d),d['base'],d['roof'],family,d['grade'],foundation)
