"""Two terrain LODs. Both share the same global 2 m boundary samples and exterior normals."""
from core import *
import struct,time,sys
import shapely as sh
from scipy.spatial import Delaunay
from scipy.ndimage import map_coordinates,gaussian_filter
from grid import original,outer,buffer
from sample import owner

def clip(tris,box):
    g=owner()
    if not g.intersects(box):return tris
    p=sh.polygons(tris)
    hit=sh.intersects(g,p)
    rest=p[hit]
    cuts=sh.difference(rest[~sh.covers(g,rest)],g)
    keep=[tris[~hit]]
    for part in sh.get_parts(cuts):
        if part.geom_type!='Polygon' or part.area<1e-8:continue
        if len(part.exterior.coords)==4 and not part.interiors:
            keep.append(np.asarray(part.exterior.coords)[:3][None])
        else:
            for tri in sh.get_parts(sh.constrained_delaunay_triangles(part)):
                keep.append(np.asarray(tri.exterior.coords)[:3][None])
    return np.concatenate(keep)

def vertices(k,lod):
    w,s,e,n=bounds(k);box=sh.box(w,s,e,n)
    if owner().covers(box):return
    z,mask=original(k,4)
    assert np.isfinite(z).all(),k
    # Add detail only where the base lattice smooths a break. Preserve observations
    # on steep grade transitions by inserting local cell centres.
    step=10 if lod==0 else 5
    b=np.arange(2,250,2);t=np.arange(step,250,step)
    y,x=np.meshgrid(t,t)
    error=abs(gaussian_filter(z,2.7 if lod==0 else 1.5)-z)[4:-4,4:-4]
    i,j=np.where(error>(.19 if lod==0 else .075))
    # Preserve bank toes, wall lips and steep channels even in the far mesh.
    sel=np.ones(len(i),bool)
    if lod==0:sel=((i%3==1)&(j%3==1))|(error[i,j]>.32)
    local=np.vstack([np.c_[x.ravel(),y.ravel()],np.c_[j[sel]+.5,i[sel]+.5],
        np.c_[b,b*0],np.c_[b,b*0+250],np.c_[b*0,b],np.c_[b*0+250,b],
        [[0,0],[0,250],[250,0],[250,250]]])
    xy=local*[1,-1]+[w,n]
    tri=clip(xy[Delaunay(local).simplices],box)
    # Weld after converting into baked float32 frame. Remove sub-float slivers.
    xz=(tri-[155235,187849])*[1,-1]
    xz=xz.astype('<f4')
    area=(xz[:,1,1]-xz[:,0,1])*(xz[:,2,0]-xz[:,0,0])-(xz[:,1,0]-xz[:,0,0])*(xz[:,2,1]-xz[:,0,1])
    rev=area<0
    xz[rev]=xz[rev,::-1]
    xz=xz[abs(area)>1e-8]
    if not len(xz):return
    pts,indices=np.unique(xz.reshape(-1,2),axis=0,return_inverse=True)
    xy=pts.astype(float)*[1,-1]+[155235,187849]
    u,v=(xy-[w,n]).T
    coords=np.array([3.5-v,3.5+u])
    h=map_coordinates(z,coords,order=1).astype(float)
    dy,dx=np.gradient(z)
    norm=np.stack([-map_coordinates(dx,coords,order=1),np.ones(len(h)),-map_coordinates(dy,coords,order=1)],1)
    if buffer().intersects(box):
        rim=sh.intersects_xy(buffer(),*xy.T)
        if rim.any():
            target,dist=outer(xy[rim])
            a=np.clip(dist/5,0,1);a=a*a*(3-2*a)
            h[rim]=a*h[rim]+(1-a)*target
    norm/=np.linalg.norm(norm,axis=1)[:,None]
    pos=np.c_[pts[:,0],h-35,pts[:,1]].astype('<f4')
    return pos,norm.astype('<f4'),indices.reshape(-1,3).astype('<u2' if len(pts)<65536 else '<u4')

def glb(key,lod,arrays):
    pos,norm,idx=arrays
    views=[];attrs=[];data=b''
    for i,a in enumerate((pos,norm,idx.ravel())):
        views.append(dict(buffer=0,byteOffset=len(data),byteLength=a.nbytes,target=34963 if i==2 else 34962))
        attrs.append(dict(bufferView=i,componentType=(5123 if idx.itemsize==2 else 5125) if i==2 else 5126,
                          count=len(a),type='SCALAR' if i==2 else 'VEC3'))
        data+=a.tobytes()
    data+=b'\0'*(-len(data)%4)
    attrs[0].update(min=pos.min(0).tolist(),max=pos.max(0).tolist())
    doc=dict(asset=dict(version='2.0',generator='RuLive R10 GEO',extras=dict(frame=['E-155235','H-35','187849-N'],lod=lod)),
        scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0,name='terrain:'+key)],
        meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1),indices=2,material=0)])],
        materials=[dict(name='GEO unpaved substrate',pbrMetallicRoughness=dict(baseColorFactor=[.36,.46,.258,1],roughnessFactor=1,metallicFactor=0))],
        buffers=[dict(byteLength=len(data))],bufferViews=views,accessors=attrs)
    h=json.dumps(doc,separators=(',',':')).encode();h+=b' '*(-len(h)%4)
    return struct.pack('<4sIII4s',b'glTF',2,28+len(h)+len(data),len(h),b'JSON')+h+struct.pack('<I4s',len(data),b'BIN\0')+data

def build(k,r):
    assets=[];stats=[]
    labels=r['campuses']
    if r['status']=='excluded' or not labels:return
    for lod in (0,1):
        arrays=vertices(k,lod)
        if arrays is None:continue
        pos,_,idx=arrays
        p=O/'cells'/k/f'terrain-{lod}.glb'
        put(p,glb(k,lod,arrays))
        west,_,south=map(float,pos.min(0));east,_,north=map(float,pos.max(0))
        bb=[west+155235,187849-north,east+155235,187849-south]
        assets.append(dict(id='terrain:'+k,campus=labels[0],campuses=labels,cells=[k],kind='terrain',lod=lod,
            path=str(p.relative_to(O)),bytes=p.stat().st_size,sha256=sha(p),bounds=bb,confidence='inferred'))
        stats.append(dict(lod=lod,vertices=len(pos),triangles=len(idx)))
    save(O/'cells'/k/'geometry.json',dict(assets=assets,statistics=stats,owner='R8 only' if not assets else 'GEO outside R8',input_sha256=sha(O/'cells'/k/'source.json')))
def index(c):
    data=[]
    for k,r in c.items():
        p=O/'cells'/k/'geometry.json'
        if p.is_file() and r['status']!='excluded':data.extend(read(p)['assets'])
    save(O/'assets.json',data)
def run(keys,skip=False):
    c=cells();t=time.monotonic()
    for i,k in enumerate(keys):
        metadata=O/'cells'/k/'geometry.json'
        if not (skip and metadata.exists()):build(k,c[k])
        if i%32==31:index(c)
    index(c)
    print('Terrain',len(keys),'cells requested',len(read(O/'assets.json')),'assets total',round(time.monotonic()-t,2),'s',flush=True)
if __name__=='__main__':run(pick([x for x in sys.argv[1:] if x!='--missing']),'--missing' in sys.argv)
