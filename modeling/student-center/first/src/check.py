import numpy as np;np.set_printoptions(precision=8,suppress=True)
from block import *
import sqlite3,json,struct,io
from pathlib import Path
raw=Path('model.glb').read_bytes()
n=struct.unpack_from('<I',raw,12)[0]
j=json.loads(raw[20:20+n]);buf=raw[28+n:]
assert len(buf)==j['buffers'][0]['byteLength']
assert j['nodes'][0]['name']=='RUL_LSC'
assert all(o['name'].startswith('RUL_LSC_') for o in j['materials']+j['nodes'][1:]+j['meshes'])
def read(i):
 v=j['bufferViews'][i];a=v['byteOffset'];return buf[a:a+v['byteLength']]
def acc(i):
 d=j['accessors'][i]
 return np.frombuffer(read(d['bufferView']),'<f4' if d['componentType']==5126 else '<u4').reshape(d['count'],-1)
for im in j['images']:
 pic=Image.open(io.BytesIO(read(im['bufferView'])))
 print(im['name'],pic.size);pic.verify()
 assert max(pic.size)<=2048
T=[];roof=[];bad=0
for mesh in j['meshes']:
 p=mesh['primitives'][0];a=p['attributes'];i=acc(p['indices']).reshape(-1,3)
 v=acc(a['POSITION']).astype(float)[:,[0,2,1]]*[1,-1,1]+[155235,187849,35]
 N=acc(a['NORMAL'])[:,[0,2,1]]*[1,-1,1]
 assert np.isfinite(v).all() and all(np.isfinite(acc(ix)).all() for ix in a.values())
 t=v[i];T.append(t)
 cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
 bad+=int(np.sum(np.sum(cross*N[i[:,0]],axis=1)<=0))
 if mesh['name']=='RUL_LSC_Roof':roof=t[cross[:,2]>0]
T=np.vstack(T);V=T.reshape(-1,3)
print('bytes triangles materials bad winding/degenerate',len(raw),len(T),len(j['materials']),bad)
print('bounds',V.min(0),V.max(0))
for i in [3,19,66,82]:
 a=uv[i]@R+O;dist=np.linalg.norm(V[:,:2]-a,axis=1);b=V[dist.argmin()]
 print(i,a,b,'offset',dist.min());assert dist.min()<.0001
x,y,z,k=np.load('.work/H8D8.npy').T
for a,b,c,d in [(30,42,54,60),(17,25,17,25),(36,37,88,97),(45,46,88,97),(3,10,0,1),(3,10,11,12),(69,71,21,23),(38,44,99,104),(59,63,23,25.5)]:
 m=z[(x>a)&(x<b)&(y>c)&(y<d)&(k==(2 if a in (38,59) else 6))]
 q=np.array([(a+b)/2,(c+d)/2])@R+O
 dt=T[:,:,:2]-q
 nxt=np.roll(dt,1,axis=1)
 hit=(dt[:,:,0]*nxt[:,:,1]-dt[:,:,1]*nxt[:,:,0])
 mask=(hit<0).all(1)
 print((a,b,c,d),len(m),round(np.median(m),3),'model top',round(np.max((hit[mask][:,[2,0,1]]*T[mask,:,2]).sum(1)/hit[mask].sum(1)),3) if mask.any() else '-')
db=sqlite3.connect('file:../../phase-1a/results/plaza.gpkg?mode=ro&immutable=1',uri=True)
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
im.save('previews/overlay.png')
# horizontal lines from outside to just in front of each recessed door
for a,b in [([61.94,98.6],[35,98.7]),([58.3,25.7],[63.1,25.7])]:
 from mesh import Run
 f=Run(a,b);local=(T[:,:,:2]-O)@R.T-f.a
 for j in [-.5,.5]:
  u=local@f.u-(23.35 if a[1]>90 else 2.4)-j
  v=local@f.v
  for dz in [0.22,1.15,2.05]:
   z=T[:,:,2]-(36.67 if a[1]>90 else 35.26)-dz
   w=u*np.roll(z,-1,1)-z*np.roll(u,-1,1)
   mask=(w>0).all(1)|(w<0).all(1)
   hits=(np.roll(w,-1,1)[mask]*v[mask]).sum(1)/w[mask].sum(1)
   assert not ((hits>.08)&(hits<6)).any(),hits
 print('approach clear',a)
