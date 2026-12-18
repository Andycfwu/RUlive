from site4176 import *
from collections import defaultdict
import io,json,struct,mapbox_earcut
from shapely.geometry.polygon import orient
pool=defaultdict(list)
prefix='RUL_DIN'
colors=dict(Stone='cfb79e',Brick='865945',Base='aa9c90',Roof='d0cdc7',Cap='e6e2d9',Glass='44616e',Sky='557683',Seal='243039',Frame='bdc2c1',Red='ad112c',Green='447769',Edge='344745',Letter='ffffff',Dark='484f50')
def face(m,pts,tex=None):
 a=np.array(pts,float)
 n=np.cross(a[1]-a[0],a[2]-a[0])
 if np.linalg.norm(n)<1e-7:return
 n/=np.linalg.norm(n)
 if tex is None:
  axis=np.array([-n[1],n[0],0]) if abs(n[2])<.9 else np.array([1.,0,0])
  axis-=n*(axis@n)
  axis/=np.linalg.norm(axis)
  tex=np.c_[a@axis,-a@np.cross(n,axis)]
  if m=='Split':tex=(tex+[0,36.603])/[1.2,.6]
  if m in ('Stone','Base','Brick','Ashlar'):
   tex=tex/([2.4,1.2] if m=='Brick' else [1.8,1.8] if m=='Stone' else [1.8,1.5])
 pool[m].append(np.c_[a,np.tile(n,(len(a),1)),tex])
def top(p,h,m='Roof',down=False):
 for g in sh.get_parts(p):
  if g.area<1e-6:continue
  rings=[np.array(r.coords[:-1]) for r in [g.exterior,*g.interiors]]
  a=np.vstack(rings)
  for t in mapbox_earcut.triangulate_float64(a,np.cumsum(list(map(len,rings)),dtype='uint32')).reshape(-1,3):
   face(m,[[*v,h] for v in a[t[::-1] if down else t]])
class Run:
 def __init__(self,a,b):
  self.a=np.array(a);self.w=np.linalg.norm(np.subtract(b,a));self.u=(b-self.a)/self.w;self.v=self.u[::-1]*[1,-1]
 def pt(self,x,y,z):return [*(self.a+self.u*x+self.v*y),z]
 def slab(self,m,l,r,b,t,i,o,slope=0):
  if min(r-l,t-b,o-i)<1e-5:return
  p=[self.pt(x,y,z+slope*y) for z in (b,t) for x,y in [(l,o),(r,o),(r,i),(l,i)]]
  for ids in [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)]:
   face(m,[p[j] for j in ids])
def tint(stair,span,mat):
 # Analytic colour ramp only. No image reflections, shadows or directional light.
 y,x=np.indices((256,512))/np.array([256,512])[:,None,None]
 a=2*np.pi*x
 v=y+.018*np.sin(a*2)+.009*np.cos(a*3)
 curve=[0,.15,.34,.43,.52,.64,.82,1]
 colors=np.array([[101,112,115],[92,105,110],[72,86,85],[62,78,78],[81,103,110],[117,138,151],[107,126,140],[83,100,114]])
 k=np.stack([np.interp(v,curve,c) for c in colors.T],axis=2)
 factor=1+.055*np.cos(3*a)+.032*np.sin(8*a)+.06*np.cos(a)
 if mat=='SmokeGlass':k=k*[.83,.83,.79]
 if mat=='ReturnGlass':k=k*[.93,.92,.88]
 if stair:k=k*[.76,.80,.83]
 return Image.fromarray(np.uint8(np.clip(k*factor[:,:,None],0,255)))
def save(textures,path='model.glb',prefix='RUL_DIN'):
 B=bytearray()
 J=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(name=prefix,children=[])],meshes=[],materials=[],images=[],textures=[],accessors=[],bufferViews=[])
 def add(key,d):
  J[key].append(d);return len(J[key])-1
 def view(raw):
  v=add('bufferViews',dict(buffer=0,byteOffset=len(B),byteLength=len(raw)))
  B.extend(raw);B.extend(bytes(-len(B)%4));return v
 def acc(a,kind):
  a=np.array(a,'uint32' if kind=='SCALAR' else 'float32')
  index=view(a.tobytes())
  J['bufferViews'][index]['target']=34963 if kind=='SCALAR' else 34962
  return add('accessors',dict(bufferView=index,componentType=5125 if kind=='SCALAR' else 5126,count=len(a),type=kind,min=np.atleast_1d(a.min(0)).tolist(),max=np.atleast_1d(a.max(0)).tolist()))
 for m,parts in pool.items():
  a=np.vstack(parts);idx=[];j=0
  for f in parts:
   idx.extend([j,j+1,j+2])
   if len(f)==4:idx.extend([j,j+2,j+3])
   j+=len(f)
  x,y=(a[:,:2]@R+O-[155235,187849]).T
  u,v=(a[:,3:5]@R).T
  attr=dict(POSITION=acc(np.c_[x,a[:,2]-35,-y],'VEC3'),NORMAL=acc(np.c_[u,a[:,5],-v],'VEC3'))
  # Subtle daylight tint across a single lite. View-dependent highlights are PBR.
  if m in ('Glazing','ReturnGlass','UpperGlass','SpanGlass','SmokeGlass','StairGlass'):
   tiles=[]
   for q in parts:
    x=q[:,:2]@np.array([-q[0,4],q[0,3]])
    z=q[:,2]
    band=m in ('SpanGlass','ReturnGlass','SmokeGlass') and z.min()>39
    heights=(40.382,43.185) if band else (36.67,43.31) if m=='StairGlass' else (35.28,38.46)
    tiles.append(np.c_[x/8,(z-heights[0])/(heights[1]-heights[0])*.975+.012])
   attr['TEXCOORD_0']=acc(np.vstack(tiles),'VEC2')
   textures[m]=dict(baseColorTexture=tint(m=='StairGlass',band,m))
  elif m in textures:attr['TEXCOORD_0']=acc(a[:,6:],'VEC2')
  if 'normalTexture' in textures.get(m,{}):
   tang=np.c_[-a[:,4],a[:,3]]
   tang[abs(a[:,5])>=.9]=[1,0]
   tang/=np.linalg.norm(tang,axis=1)[:,None]
   tang=np.c_[tang,tang[:,0]*0]
   tang-=a[:,3:6]*(a[:,3:6]*tang).sum(1)[:,None]
   tang/=np.linalg.norm(tang,axis=1)[:,None]
   tx,ty=(tang[:,:2]@R).T
   attr['TANGENT']=acc(np.c_[tx,tang[:,2],-ty,tx*0-1],'VEC4')
  metal=m in ['Frame','Green','Edge','Glass','Sky']
  pbr=dict(baseColorFactor=[*((np.array(list(bytes.fromhex(colors[m])))/255)**2.2),1],metallicFactor=.48 if metal else 0,roughnessFactor=.16 if m in ['Glass','Sky'] else .36 if metal else .79)
  if m.startswith('Glass') or m in ('Sky','Vision','Shadow'):
   # campusLight uses surface name and finish. No layered panes or image reflection.
   pbr.update(metallicFactor={'Shadow':.48,'Vision':.55,'GlassOlive':.25,'GlassShade':.33,'GlassLow':.68}.get(m,.61),
              roughnessFactor={'Shadow':.145,'Vision':.12,'GlassOlive':.31,'GlassShade':.32,'GlassLow':.12}.get(m,.165))
  if m in ('GlassLow','GlassCool','GlassBlue','GlassReturn','Vision','GlassWarm','Glass'):
   pbr.update(metallicFactor=.28,roughnessFactor=.205)
   pbr['baseColorFactor'][:3]=[min(1,c*1.44) for c in pbr['baseColorFactor'][:3]]
  if m in ('Glazing','ReturnGlass','SmokeGlass','UpperGlass','SpanGlass','StairGlass'):
   pbr.update(metallicFactor=.16,roughnessFactor=.19)
   if m=='StairGlass':pbr['baseColorFactor'][3]=.49
  if m in ('Silver','Extrusion','EdgeLight'):pbr.update(metallicFactor=.22,roughnessFactor=.295)
  if m in ('Bead','Frame','Anodized','Type','Hem','Fold','Sill','Reveal'):
   pbr.update(metallicFactor=.54,roughnessFactor=.285)
  if m in ('Red','Claret','Soffit'):pbr.update(metallicFactor=.18,roughnessFactor=.35)
  if m in textures and 'normalTexture' in textures[m]:pbr.update(roughnessFactor=1.0)
  name=prefix+'_'+m
  mat=dict(name=name,pbrMetallicRoughness=pbr)
  if m=='CanopyLetters':mat.update(emissiveFactor=[.96,.974,1.])
  if m=='Transom':
   mat.update(alphaMode='BLEND')
   pbr.update(metallicFactor=.08,roughnessFactor=.16)
   pbr['baseColorFactor'][3]=.39
  if m=='Lantern':mat.update(emissiveFactor=[1.,.78,.425])
  if m=='StairGlass':mat.update(alphaMode='BLEND')
  for kind,im in textures.get(m,{}).items():
   raw=io.BytesIO();im.save(raw,format='PNG')
   ref=dict(index=add('textures',dict(source=add('images',dict(bufferView=view(raw.getvalue()),mimeType='image/png',name=name+kind)))))
   if kind=='normalTexture':mat[kind]=ref
   else:pbr[kind]=ref
   if kind=='baseColorTexture':pbr['baseColorFactor'][:3]=[1]*3
   if m=='Letter':mat.update(alphaMode='MASK',alphaCutoff=.45)
  prim=dict(attributes=attr,indices=acc(idx,'SCALAR'),material=add('materials',mat))
  J['nodes'][0]['children'].append(add('nodes',dict(name=name,mesh=add('meshes',dict(name=name,primitives=[prim])))))
 J['buffers']=[dict(byteLength=len(B))]
 if not J['images']:del J['images'],J['textures']
 raw=json.dumps(J).encode();raw+=b' '*(-len(raw)%4)
 open(path,'wb').write(struct.pack('<4s4I',b'glTF',2,28+len(raw)+len(B),len(raw),0x4e4f534a)+raw+struct.pack('<II',len(B),0x004e4942)+B)
