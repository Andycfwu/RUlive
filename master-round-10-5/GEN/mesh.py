"""Metric, deterministic surface compiler. All writes belong to the caller."""
import io,struct,json,math
from collections import defaultdict,Counter
from functools import lru_cache
from PIL import Image,ImageDraw,ImageFont
import numpy as np, shapely as sh
from shapely.geometry import Polygon
ORIGIN=np.array([155235.,187849.,35.])
def encode(a):return json.dumps(a,separators=(',',':'),allow_nan=False).encode()
def pad(b,c=b'\0'):return b+c*(-len(b)%4)
def local(p):return np.column_stack([p[:,0]-155235,p[:,2]-35,187849-p[:,1]]).astype('<f4')
def enh(p):return p[:,[0,2,1]]*[1,-1,1]+ORIGIN
def dec(b):
 n=struct.unpack_from('<I',b,12)[0];doc=json.loads(b[20:20+n])
 def get(i):
  a=doc['accessors'][i];v=doc['bufferViews'][a['bufferView']]
  t=np.dtype({5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
  k={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
  return np.ndarray((a['count'],k),dtype=t,buffer=b,offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',k*t.itemsize),t.itemsize))
 return doc,get

# One shared atlas. Facades are typological color studies, never observations.
colors={'brick':'995945','stone':'c6b29c','ribbon':'ab795e','roof':'c7c4bd','green':'295e55','trim':'e2dac8','soffit':'817971','base':'7a736b','glass':'284755','red':'ac142c'}
@lru_cache(None)
def atlas(joyce=False):
 im=Image.new('RGB',(128,1024),'#fff');d=ImageDraw.Draw(im)
 for j,fam in enumerate(('brick','stone','ribbon')):
  def rect(x,y,X,Y,c):d.rectangle((x,j*256+y,X,j*256+Y),fill='#'+c)
  rect(0,0,127,255,colors[fam])
  if j==0:
   for y in range(0,256,6):
    rect(0,y,127,y,'905745')
    for x in range(12 if y%12 else 0,128,24):rect(x,y,x,y+5,'905745')
  if j==1:
   for x in [0,64]:rect(x,0,x,255,'a18c78')
  for y in [13,89,165]:
   rect(0,y-4,127,y-3,'694b40' if j!=1 else '9d8c7a')
   rect(0,y-2,127,y,'d5c3ac' if j!=0 else 'b37558')
   for l,r in [[(16,52),(76,112)],[(8,57),(70,119)],[(0,127)]][j]:
    rect(l,y+9,r,y+59,'513f38');rect(l+2,y+11,r-2,y+57,'c6bfb0')
    rect(l+4,y+13,r-4,y+55,'344952')
    rect(l+5,y+17,r-5,y+49,'526f7b')
    rect(l+5,y+36,r-5,y+50,'395461')
    rect(l+3,y+23,r-3,y+24,'28383c')
    for x in ([25,50,77,102] if j==2 else [(l+r)//2]):rect(x,y+12,x+1,y+56,'27383d')
    rect(l,y+58,r,y+60,'e0d9cb')
  rect(0,0,127,6,'e1daca');rect(0,7,127,9,'574e46')
  rect(0,242,127,255,'857975')
 for i,c in enumerate(colors.values()):d.rectangle((0,768+i*14,127,781+i*14),fill='#'+c)
 d.rectangle((0,908,127,983),fill='#243941')
 for x in range(0,128,32):d.line((x,908,x,983),fill='#6e7a7d',width=1)
 for y in range(913,983,13):d.line((0,y,127,y),fill='#738085')
 d.rectangle((0,909,127,911),fill='#174238')
 if joyce:
  d.rectangle((0,984,127,1023),fill='#ab1028')
  label='LIVINGSTON STUDENT CENTER'
  font=ImageFont.load_default(size=50)
  ink=Image.new('L',(900,100),0)
  ImageDraw.Draw(ink).text((5,5),label,font=font,fill=255,stroke_width=1)
  ink=ink.crop(ink.getbbox()).resize((118,9),Image.Resampling.LANCZOS)
  im.paste('#fff6e3',(5,999),ink)
 b=io.BytesIO();im.save(b,'PNG',compress_level=9);return b.getvalue()
def glb(id,lod,items):
 pos=[];uv=[];rgb=[];ix=[]
 for pts,idx,mat,coords in items:
  ix.extend(len(pos)+np.asarray(idx));pos.extend(pts)
  if lod:uv.extend(coords if coords is not None else [(.5,(775+list(colors).index(mat)*14)/1024)]*len(pts))
  else:rgb.extend([list(bytes.fromhex(colors[mat]))]*len(pts))
 p=local(np.array(pos));ix=np.array(ix,dtype='<u2' if len(pos)<65536 else '<u4').reshape(-1,3)
 t=p[ix].astype(float);cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);area=np.linalg.norm(cross,axis=1)
 if not area.min()>1e-9:raise ValueError((id,'degenerate',enh(t[area.argmin()])))
 normals=np.zeros_like(p);normals[ix.flatten()]=np.repeat(cross/area[:,None],3,axis=0)
 # Welded topology, using exactly the serialized float positions.
 v,inv=np.unique(p,axis=0,return_inverse=True)
 q=inv.reshape(-1)[ix];sides=Counter((int(a),int(b)) for a,b in zip(q.flatten(),np.roll(q,-1,axis=1).flatten()))
 bad=[(a,b) for (a,b),count in sides.items() if count!=1 or sides[b,a]!=1]
 if bad:raise ValueError((id,'open/nonmanifold',len(bad),enh(v[np.array(bad[:2]).flatten()])))
 assert np.all((normals[ix]*cross[:,None,:]).sum(2)>.999*area[:,None])
 name='building:'+id
 # Collapse coplanar triangle soup while preserving creases, atlas seams and tints.
 extra=np.asarray(uv if lod else rgb,dtype='<f4')
 _,unique,reindex=np.unique(np.c_[p,normals,extra],axis=0,return_index=True,return_inverse=True)
 ix=reindex.reshape(-1)[ix].astype('<u2' if len(unique)<=65535 else '<u4')
 p,normals=p[unique],normals[unique]
 if lod:uv=extra[unique]
 else:rgb=extra[unique]
 doc=dict(asset=dict(version='2.0',generator='RuLive GEN 10'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name=name,mesh=0,extras=dict(lod=lod,confidence='inferred',facade='illustrative only',navigable=False))],meshes=[],materials=[],accessors=[],bufferViews=[])
 buf=bytearray()
 def view(b,target=None):
  a=dict(buffer=0,byteOffset=len(buf),byteLength=len(b))
  if target:a['target']=target
  doc['bufferViews'].append(a);buf.extend(pad(b));return len(doc['bufferViews'])-1
 def acc(arr,typ,comp,**kw):
  doc['accessors'].append(dict(bufferView=view(arr.tobytes(),34963 if typ=='SCALAR' else 34962),type=typ,componentType=comp,count=len(arr),**kw))
  return len(doc['accessors'])-1
 attrs=dict(POSITION=acc(p,'VEC3',5126,min=p.min(0).tolist(),max=p.max(0).tolist()),NORMAL=acc(normals,'VEC3',5126))
 pbr=dict(roughnessFactor=.83,metallicFactor=0)
 if lod:
  attrs['TEXCOORD_0']=acc(np.array(uv,'<f4'),'VEC2',5126)
  doc.update(images=[dict(mimeType='image/png',bufferView=view(atlas(id=='4160')))],textures=[dict(source=0,sampler=0)],samplers=[dict(wrapS=10497,wrapT=33071)])
  pbr['baseColorTexture']=dict(index=0)
 else:attrs['COLOR_0']=acc(((np.array(rgb)/255)**2.2).astype('<f4'),'VEC3',5126)
 doc['materials']=[dict(name='GEN_Atlas' if lod else 'GEN_Mass',pbrMetallicRoughness=pbr)]
 doc['meshes']=[dict(name=name,primitives=[dict(attributes=attrs,indices=acc(ix.flatten(),'SCALAR',5123 if ix.dtype.itemsize==2 else 5125),material=0)])]
 doc['buffers']=[dict(byteLength=len(buf))]
 j=pad(encode(doc),b' ');return struct.pack('<4s4I',b'glTF',2,28+len(j)+len(buf),len(j),0x4e4f534a)+j+struct.pack('<II',len(buf),0x004e4942)+buf

def separate(poly):
 # A shared point in plan extrudes to a four-face edge. Offset only the
 # contacting inner ring or later part and preserve the ring/part counts.
 parts=[];changed=False
 for g in sh.get_parts(poly):
  holes=[]
  for ring in g.interiors:
   hole=Polygon(ring)
   if ring.intersects(g.exterior) or any(other.intersects(hole) for other in holes):
    hole=hole.buffer(-.0016,join_style='mitre',mitre_limit=1.5);changed=True
   holes.append(hole)
  clean=Polygon(g.exterior,[q.exterior for q in holes])
  if any(clean.intersects(prev) for prev in parts):
   clean=clean.buffer(-.0025,join_style='mitre',mitre_limit=1.5);changed=True
  assert not clean.is_empty and clean.geom_type=='Polygon' and len(clean.interiors)==len(g.interiors)
  parts.append(clean)
 if not changed:return poly,.002
 return (parts[0] if len(parts)==1 else sh.MultiPolygon(parts)),.0005

def cells(poly,layers,base,roof):
 # Node the network once so adjacent cells share identical vertices.
 poly,precision=separate(poly)
 lines=[poly.boundary]+[g.boundary for g,_,_ in layers]
 grid=sh.union_all(lines,grid_size=precision)
 for cell in sh.get_parts(sh.polygonize(sh.get_parts(grid))):
  p=cell.representative_point()
  if not poly.covers(p):continue
  bot,top,mat=base,roof,'roof'
  for region,under,over in layers:
   if region.contains(p):
    if under is not None:bot=under
    if over is not None:top,mat=over
  yield sh.orient_polygons(cell),float(bot),top,mat

def compile_mesh(id,lod,poly,layers,base,roof,family,grade,foundation=None):
 items=[];edge=defaultdict(list);levels=defaultdict(set)
 for cell,bot,top,mat in cells(poly,layers,base,roof):
  def z(p):return round(float(top(np.array(p)) if callable(top) else top),4)
  for tri in sh.get_parts(sh.constrained_delaunay_triangles(cell)):
   pts=list(sh.orient_polygons(tri).exterior.coords)[:3]
   items.append(([(*p,z(p)) for p in pts],[0,1,2],mat,None))
   items.append(([(*p,bot) for p in pts],[2,1,0],'red' if mat=='red' else 'soffit',None))
  for ring in [cell.exterior,*cell.interiors]:
   for a,b in zip(ring.coords,ring.coords[1:]):
    za,zb=z(a),z(b)
    assert min(za,zb)>bot,(id,bot,za,zb)
    levels[a].update((bot,za));levels[b].update((bot,zb))
    edge[tuple(sorted([a,b]))].append((a,b,bot,za,zb,mat))
 def wall(a,b,l,r,h,k,style):
  width=math.dist(a,b)
  if r==k and l==h:return
  assert r<=k and l<=h,(a,b,l,r,h,k)
  # Split along the diagonal and fan to every change of elevation at either end.
  ls=sorted(i for i in levels[a] if l<=i<=h)
  rs=sorted(i for i in levels[b] if r<=i<=k)
  coords=[(*a,i) for i in ls]+[(*b,i) for i in rs]
  m=len(ls);idx=[]
  for i in range(m,len(coords)-1):idx.extend([0,i,i+1])
  for i in range(m-1):idx.extend([i,len(coords)-1,i+1])
  uv=None
  if lod and style in ('brick','ribbon','stone') and width>=2.5 and min(h,k)-max(l,r,grade)>2.8:
   row=('brick','stone','ribbon').index(style)
   n=min(3,max(1,round((min(h,k)-max(grade,l,r))/3.9)))
   count=max(1,round(width/(6 if style!='ribbon' else 7)))
   uv=[(0 if j<m else count,(row*256+3+((h if j<m else k)-p[2])/((h-l) if j<m else (k-r))*(n*76+10))/1024) for j,p in enumerate(coords)]
  if lod and id=='4160' and style=='red' and a[1]-b[1]<-2 and a[0]-b[0]>3.8:
   uv=[(.005 if j<m else .995,(994+(h-p[2])/(h-l)*19)/1024) for j,p in enumerate(coords)]
  if lod and style=='glass' and width>.75:
   uv=[(0 if j<m else max(1,round(width/5)),(909+min(73,(max(h,k)-p[2])*8))/1024) for j,p in enumerate(coords)]
  items.append((coords,idx,style,uv))
 plinth=round(grade+.18,4)
 # Share every horizontal seam at both ends, including returns and inner rings.
 courses=[plinth]
 if lod:
  while courses[-1]+14.8<max(max(z) for z in levels.values()):
   courses.append(round(courses[-1]+11.4,4))
  for a in levels:
   levels[a].update(z for z in courses if min(levels[a])<z<max(levels[a]))
 for halves in edge.values():
  assert len(halves)<=2
  for a,b,bot,za,zb,mat in halves:
   if len(halves)==1:
    style=family if bot==base else 'trim'
    if mat=='red':style='red'
    if mat=='green' and bot>base:style='glass'
    if lod and bot==base and min(za,zb)>plinth>bot:
     wall(a,b,bot,bot,plinth,plinth,'base')
     start=plinth
     for seam in courses[1:]:
      if seam+2.8>=min(za,zb):break
      wall(a,b,start,start,seam,seam,style)
      start=seam
     wall(a,b,start,start,za,zb,style)
    else:wall(a,b,bot,bot,za,zb,style)
    continue
   _,_,low,hb,ha,m2=halves[1-halves.index((a,b,bot,za,zb,mat))]
   if low>bot:wall(a,b,bot,bot,low,low,'ribbon' if id=='4160' and low>39 else 'base')
   if za>ha or zb>hb:wall(a,b,ha,hb,za,zb,'glass' if mat=='green' else 'trim' if mat=='trim' else 'stone')
 if foundation:items=foundation(items,base)
 return glb(id,lod,items)
