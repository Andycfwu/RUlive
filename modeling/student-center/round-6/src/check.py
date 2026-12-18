import numpy as np;np.set_printoptions(precision=8,suppress=True)
from block import *
import sqlite3,json,struct,io
from pathlib import Path
import sys
study='--study' in sys.argv
candidate='studies/openings.glb' if study else 'model.glb'
raw=Path(candidate).read_bytes()
n=struct.unpack_from('<I',raw,12)[0]
j=json.loads(raw[20:20+n]);buf=raw[28+n:]
assert len(buf)==j['buffers'][0]['byteLength']
assert j['nodes'][0]['name']=='RUL_LSC'
assert all(o['name'].startswith('RUL_LSC_') for o in j['materials']+j['nodes'][1:]+j['meshes'])
def read(i):
 v=j['bufferViews'][i];a=v['byteOffset'];return buf[a:a+v['byteLength']]
def acc(i):
 d=j['accessors'][i]
 return np.frombuffer(read(d['bufferView']),'<f4' if d['componentType']==5126 else '<u2' if d['componentType']==5123 else '<u4').reshape(d['count'],-1)
for im in j['images']:
 pic=Image.open(io.BytesIO(read(im['bufferView'])))
 print(im['name'],pic.size);pic.verify()
 assert max(pic.size)<=2048
T=[];groups={};roof=[];bad=0
for mesh in j['meshes']:
 p=mesh['primitives'][0];a=p['attributes'];i=acc(p['indices']).reshape(-1,3)
 v=acc(a['POSITION']).astype(float)[:,[0,2,1]]*[1,-1,1]+[155235,187849,35]
 N=acc(a['NORMAL'])[:,[0,2,1]]*[1,-1,1]
 assert np.isfinite(v).all() and all(np.isfinite(acc(ix)).all() for ix in a.values())
 if 'normalTexture' in j['materials'][p['material']]:
  tan=acc(a['TANGENT']).astype(float);M=acc(a['NORMAL']).astype(float)
  error=max(abs(np.linalg.norm(tan[:,:3],axis=1)-1).max(),abs((M*tan[:,:3]).sum(1)).max())
  print(mesh['name'],'tangents',len(tan),'max unit or orthogonality error',error)
  assert error<1e-5 and (tan[:,3]==-1).all()
 t=v[i];T.append(t);groups[mesh["name"][8:]]=t
 cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
 bad+=int(np.sum(np.sum(cross*N[i[:,0]],axis=1)<=0))
 if mesh['name']=='RUL_LSC_Roof':roof=t[cross[:,2]>0]
T=np.vstack(T);V=T.reshape(-1,3)
print('bytes triangles materials bad winding/degenerate',len(raw),len(T),len(j['materials']),bad)
assert not bad and len(raw)<10*1024**2 and len(T)<100000
assert j['scenes']==[{'nodes':[0]}] and set(j['nodes'][0])=={'name','children'}
print('bounds',V.min(0),V.max(0))
for i in [3,19,47,48,66,82]:
 a=uv[i]@R+O;dist=np.linalg.norm(V[:,:2]-a,axis=1);b=V[dist.argmin()]
 print(i,a,b,'offset',dist.min());assert dist.min()<.0001
x,y,z,k=np.load('.work/H8D8.npy').T
for a,b,c,d in [(30,42,54,60),(17,25,17,25),(36,37,88,97),(45,46,88,97),(3,10,0,1),(3,10,11,12),(69,71,21,23)]:
 m=z[(x>a)&(x<b)&(y>c)&(y<d)&(k==(2 if a in (38,59) else 6))]
 q=np.array([(a+b)/2,(c+d)/2])@R+O
 dt=T[:,:,:2]-q
 nxt=np.roll(dt,1,axis=1)
 hit=(dt[:,:,0]*nxt[:,:,1]-dt[:,:,1]*nxt[:,:,0])
 mask=(hit<0).all(1)
 assert abs(np.max((hit[mask][:,[2,0,1]]*T[mask,:,2]).sum(1)/hit[mask].sum(1))-np.median(m))<.10
 print((a,b,c,d),len(m),round(np.median(m),3),'model top',round(np.max((hit[mask][:,[2,0,1]]*T[mask,:,2]).sum(1)/hit[mask].sum(1)),3) if mask.any() else '-')
db=sqlite3.connect('file:../../../phase-1a/results/plaza.gpkg?mode=ro&immutable=1',uri=True)
im=Image.new('RGB',(1650,960),'#f5f4ee');d=ImageDraw.Draw(im)
def label(x,y,t,size=22,color='#183953'):
 d.text((x,y),t,font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',size),fill=color)
label(36,30,'4160    /    Livingston Student Center',36)
label(36,90,'Grid north up    •    EPSG 6526    /    metres')
label(900,40,'Exported GLB    /    overhead',32)
label(900,88,'Teal   projected triangles       Red   Rutgers GIS',21)
gis=uv@R+O
for X,Y,s,off in [(155030,187990,1.94,0),(155254,187720,5.3,830)]:
 def px(a):return [tuple(v) for v in ((a-[X,Y])*[s,-s]+[off+35,145])]
 if not off:
  for k,g in db.execute('select block,geom from Rutgers_footprints'):
   p=sh.from_wkb(g[40:]);d.polygon(px(np.array(p.exterior.coords)),'#becbd0')
   label(*px(np.array(p.representative_point().coords))[0],k)
  d.line(px(np.array([[155070,187700],[155470,187700]])),'#7b8085',2)
  label(55,721,'Raster limit',17)
 for t in T:d.polygon(px(t[:,:2]),'#348d87')
 d.line(px(gis),'#cd3e29',3)
 d.line((off+65,890,off+65+s*50,890),'#183953',4);label(off+65,902,'50 m',18)
im.save('studies/overlay.png' if study else 'previews/overlay.png')
from entries import S,P,D
assert bad==0 and j['scenes'][0]['nodes']==[0]
assert all(not set(q)&{'translation','matrix','rotation','scale','camera'} for q in j['nodes'])
assert len(T)<=100000 and len(raw)<=10*1048576
def points(name,f):
 g=groups[name].reshape(-1,3)
 return np.c_[f.xd(g[:,:2]),g[:,2]-f.height]
for name,f in [('Street',D),('Plaza',P)]:
 slab=points('Sill',f)
 slab=slab[(np.abs(slab[:,2])<.0001)&(np.abs(slab[:,1])<.15)]
 assert np.allclose([slab[:,0].min(),slab[:,0].max()],f.opening,atol=.00003)
 print(name,'threshold top range NAVD88',f.height+slab[:,2].min(),f.height+slab[:,2].max())
 leaves=points('Shadow',f)
 local=f.xd(T[:,:,:2])
 rays=0
 for a,c in f.pairs:
  for xx in [a,(a+c)/2,c]:
   error=np.linalg.norm(leaves-[xx,0,.012],axis=1).min()
   print('leaf jamb or center EN',f.en(xx,0),'XYZ error',error)
   assert error<.00003
  for xx in [a+.20,a+.42,c-.42,c-.20]:
   u=local[:,:,0]-xx;v=local[:,:,1]
   for dz in [.045,.43,1.15,2.05]:
    z=T[:,:,2]-f.height-dz
    w=u*np.roll(z,-1,1)-z*np.roll(u,-1,1)
    mask=(w>0).all(1)|(w<0).all(1)
    hits=(np.roll(w,-1,1)[mask]*v[mask]).sum(1)/w[mask].sum(1)
    assert not ((hits>.18)&(hits<6)).any(),(xx,dz,hits)
    rays+=1
 print(name,'clear approach rays',rays)
from entries import D,piers,back,recess,inside,wall_end
from collections import Counter
import csv,hashlib
for row in list(csv.DictReader(open('contacts.csv')))[:30]:
 f=D if row['name'].startswith('Street') else P
 assert np.linalg.norm(f.en(float(row['x']),.10 if row['name'].endswith('_out') else 0)-[float(row['E']),float(row['N'])])<.00001
 assert abs(f.height-float(row['tested_H']))<.00001
 ax=points('Anodized',f)
 for x in (f.opening[0]-.032,f.opening[1]+.032):
  assert np.any((abs(ax[:,0]-x)<.000025)&(abs(ax[:,2])<.000025))
# A conservative box test against the triangle extents, including all hardware.
local=np.dstack([D.xd(T[:,:,:2]),T[:,:,2]-D.height])
lo,hi=local.min(1),local.max(1)
def clear(label,a,b):
 hit=((lo<b)&(hi>a)).all(1)
 print(label,a,b,'overlapping triangle bounds',hit.sum())
 assert not hit.any(),local[hit][:2]
clear('Window corridor',[-19.40,.32,-.01],[-1.35,2.72,2.48])
for l,r in piers:
 for x in (l,r):
  p=points('Stone',D)
  err=np.linalg.norm(p-[x,back+recess,.606],axis=1).min()
  assert err<.00003
 g=points('Split',D)
 assert np.linalg.norm(g-[l-.032,back+recess-.032,-.07],axis=1).min()<.00003
print('post shaft backs and collar backs in door frame',back+recess,back+recess-.032)
for x,d,z in [(inside,wall_end-.012,41.59),(inside,wall_end-.012,D.height+.575)]:
 assert np.linalg.norm(points('Stone',S)-[x,d,z-S.height],axis=1).min()<.00003
a,b,c=T.transpose(1,0,2)
up=np.cross(b-a,c-a)[:,2]
a,b,c=T[abs(up)>1e-7].transpose(1,0,2)
def above(x,d):
 r,s=np.linalg.solve(np.stack([b[:,:2]-a[:,:2],c[:,:2]-a[:,:2]],2),(D.en(x,d)-a[:,:2])[:,:,None])[:,:,0].T
 q=a[:,2]+r*(b[:,2]-a[:,2])+s*(c[:,2]-a[:,2])-D.height
 return min(q[(r>=0)&(s>=0)&(r+s<=1)&(q>.2)])
values=[above(-1.35,d) for d in [1,3.08,3.5,5.5]]
print('canopy clear height at 1,3.08,3.5,5.5',np.round(values,4))
assert max(abs(np.array(values[:2])-2.805))<.006 and abs((values[3]-values[2])/2-.218)<.004
assert len(j['images'])==15 and all('uri' not in item for item in j['images']+j['buffers'])
assert not j.get('cameras') and not j.get('extensions')
print('SHA-256',hashlib.sha256(raw).hexdigest())
from controls import trials
if trials:
 table=list(csv.DictReader(open('stations.csv')))
 for name,f,x,w,d,h,n in trials:

  station=[row for row in table if row['name']==name and float(row['outward_m'])==0]
  assert len(station)==3
  g=groups['Sill'].reshape(-1,3)
  pane=groups['Shadow'].reshape(-1,3)
  for row,xx in zip(station,[x-w/2,x,x+w/2]):
   q=(f.a+f.u*xx+f.v*d)@R+O
   assert np.linalg.norm(q-[float(row['E']),float(row['N'])])<.00001 and abs(float(row['trial_H'])-h)<.00001
   if row['axis']!='center':
    assert np.linalg.norm(g-[*(q+.084*f.v@R),h],axis=1).min()<.00003
    assert np.linalg.norm(pane-[*q,h+.015],axis=1).min()<.00003
  # Approach, both leaf axes, plus jamb offsets. Test beyond hardware only.
  Q=((T[:,:,:2]-O)@R.T-f.a)@np.array([f.u,f.v]).T
  count=0
  for xx in np.linspace(x-w/2+.175,x+w/2-.175,4):
   for dz in [.045,.43,1.15,2.05]:
    u=Q[:,:,0]-xx; z=T[:,:,2]-h-dz
    area=u*np.roll(z,-1,1)-z*np.roll(u,-1,1)
    mask=(area>0).all(1)|(area<0).all(1)
    hits=(np.roll(area,-1,1)[mask]*Q[mask, :,1]).sum(1)/area[mask].sum(1)-d
    assert not ((hits>.18)&(hits<1.75)).any(),(name,xx,dz,hits)
    count+=1
  print(name,'clear building rays',count,'sill H',h,'center sill - terrain mm',station[1]['sill_minus_ground_mm'])
# Test actual corner vertices and cap levels on added geometry.
for mat,p in [('Cap',[-2.80,36.96,39.85]),('Stone',[-2.97,37.02,40.15]),('Cap',[-2.99,37.038,40.20]),('Brick',[23.22,65.83,42.47])]:
 pts=groups[mat].reshape(-1,3)
 err=np.linalg.norm(pts-[*(np.array(p[:2])@R+O),p[2]],axis=1).min()
 print(mat,p,'vertex delta',err);assert err<.00003
# Verify both perpendicular banks have the five leading blades at the intended depth.
from controls import edge
for number in [53,57]:
 f=edge(number)
 for height in np.linspace(37.53,42.24,5):
  q=(f.a+f.u*(.54-.035)+.94*f.v)@R+O
  assert np.linalg.norm(groups['Anodized'].reshape(-1,3)-[*q,height+.042],axis=1).min()<.00003
 print('verified shade leading edges',number,5)
# Compare actual geometry and all exported attributes outside the edited areas.
def fingerprint(path):
 global j,buf
 data=Path(path).read_bytes();n=struct.unpack_from('<I',data,12)[0]
 j=json.loads(data[20:20+n]);buf=data[28+n:]
 seam=Counter();records=Counter();original_images={}
 for im in j['images']:original_images[im['name']]=hashlib.sha256(read(im['bufferView'])).hexdigest()
 for mesh in j['meshes']:
  p=mesh['primitives'][0];at=p['attributes'];idx=acc(p['indices']).reshape(-1,3)
  v=acc(at['POSITION']).astype(float)[:,[0,2,1]]*[1,-1,1]+[155235,187849,35]
  uvv=(v[:,:2]-O)@R.T
  x,y=uvv.T
  # Each edit envelope is independent. A triangle crossing the boundary must be byte-identical.
  lawn=(x>=-3.1)&(x<=3.90)&(y>=6.90)&(y<=42.62)
  plant=(x>3.78)&(x<14.16)&(y>32.76)&(y<37.22)&(v[:,2]>=44.30)
  cross=(x>5.46)&(x<27.13)&(y>.6)&(y<4.8)
  wrap=(x>.53)&(x<=5.61)&(y>.48)&(y<7.23)
  ret=(x>=6.0)&(x<23.91)&(y>=46.1)&(y<47.38)
  wing=(x>21.7)&(x<24.4)&(y>46.44)&(y<87.32)
  drive=(x>=64.05)&(x<72.24)&(y>=41.95)&(y<100)
  keep=((x>34.62)&(x<35.5)&(y>=87)&(y<99))|wrap|lawn|((x>=5)&(x<24.6)&(y>=45.9)&(y<88))|drive|((x>29.5)&(x<37)&(y>99.7)&(y<100.8))
  # Include complete junction and both approved entrances even at envelope boundaries.
  keep&=~((x>=15.76)&(x<=20.38)&(y>2.95)&(y<3.62)&(v[:,2]>39.361))
  fixed=idx[~keep[idx].all(axis=1)]
  a=np.hstack([acc(at[k]) for k in sorted(at)])
  # Treat signed zeros as equal. No tolerance or coordinate rounding.
  a[a==0]=0
  records.update((mesh['name'],row.tobytes()) for row in a[fixed])
  from controls import edge
  f=edge(47);q=uvv-f.a
  shared=(q@f.u>=-.001)&(q@f.u<=f.w+.001)&(abs(q@f.v)<.001)
  seam.update((mesh['name'],row.tobytes()) for row in a[idx[shared[idx].all(axis=1)]])
 return records,original_images,seam
old,original,joint=fingerprint('../round-5/model.glb')
new,current,newjoint=fingerprint(candidate)
print('junction original face triangles',sum(joint.values()),'missing',sum((joint-newjoint).values()))
assert joint and not (joint-newjoint)
print('preserved original textures',sum(original[k]==current[k] for k in original))
assert all(original[k]==current[k] for k in original)
print('triangles outside revision envelopes',sum(old.values()),'removed',sum((old-new).values()),'added',sum((new-old).values()))
assert old==new,Counter(k for k,row in (old-new))
