"""Window schedules are design controls, not measured bay counts."""
from plan import *
from io import BytesIO
from PIL import Image
def masonry(bpy,m):
 # Original 8 stretchers x 20 courses. Physical repeat 1.64 x 1.36 m.
 rng=np.random.default_rng(4153)
 y,x=np.mgrid[:800,:960]
 u=(x+(y//40%2)*60)%960;brick=(y//40)*8+u//120
 offset=rng.normal(0,10,(160,1))+rng.normal(0,3,(160,3))
 tone=np.array([127,73,59])+offset[brick]+rng.normal(0,5,(*x.shape,1))
 a=np.minimum(np.minimum(u%120,119-u%120),np.minimum(y%40,39-y%40))
 t=np.clip((a+rng.normal(0,.46,x.shape)-1.25)/1.8,0,1)[...,None]
 rgb=np.clip(t*tone+(1-t)*(np.array([177,148,122])+rng.normal(0,7,(*x.shape,1))),0,255)
 out=BytesIO();Image.fromarray(rgb.astype('uint8')).resize((1024,1024),Image.Resampling.LANCZOS).save(out,format='PNG')
 raw=out.getvalue()
 im=bpy.data.images.new('RUL_LSH_RunningBond',width=1024,height=1024,alpha=False)
 im.source='FILE';im.pack(data=raw,data_len=len(raw));im.colorspace_settings.name='sRGB'
 nodes=m.node_tree.nodes
 tex=nodes.new('ShaderNodeTexImage');tex.image=im;tex.location=(-450,200)
 m.node_tree.links.new(tex.outputs[0],nodes['Principled BSDF'].inputs['Base Color'])
def unwrap(mesh,p,polys,indices,mat):
 if 'Brick' not in mat:return
 idx=list(mat).index('Brick')
 uv=mesh.uv_layers.new(name='Bond')
 values=np.zeros((len(p),2),dtype='f')
 for ix,k in zip(polys,indices):
  if k!=idx:continue
  pts=p[ix]
  a=pts[1,:2]-pts[0,:2]
  if np.linalg.norm(a)<1e-6:a=pts[2,:2]-pts[0,:2]
  values[ix,0]=pts[:,:2]@unit(a)/1.64
  values[ix,1]=pts[:,2]/1.36
 uv.data.foreach_set('uv',values.ravel())
