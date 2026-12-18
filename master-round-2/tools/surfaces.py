"""Conforming terrain, paved plaza, and shade trees for the master build."""
from plan import *
from scipy.spatial import ConvexHull
from PIL import Image
from collections import defaultdict
import struct

raw=Path('../master/assets/RuLive-Master.glb').read_bytes()
length=struct.unpack_from('<I',raw,12)[0]
model=json.loads(raw[20:20+length])
def attr(i):
    a=model['accessors'][i]; b=model['bufferViews'][a['bufferView']]
    k={'VEC3':3,'SCALAR':1}[a['type']]
    dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']])
    return np.ndarray((a['count'],k),dt,raw,28+length+a.get('byteOffset',0)+b.get('byteOffset',0), (b.get('byteStride',dt.itemsize*k),dt.itemsize))
def read(name):
    n=next(o for o in model['nodes'] if o['name']==name)
    p=model['meshes'][n['mesh']]['primitives'][0]
    v=attr(p['attributes']['POSITION'])+np.array(n.get('translation',[0.,0.,0.]))
    return v,attr(p['indices']).reshape(-1,3)
V,I=read('Terrain / Student Center')
H=V[:63*221,1].reshape(63,221)
def grade(q):
    # Match the original piecewise linear southern surface at arbitrary points.
    x,z=(q[:,0]+165)/2,(q[:,1]-149)/2
    i,j=x.astype(int).clip(0,219),z.astype(int).clip(0,61)
    fx,fz=x-i,z-j
    a,b,c,d=H[j,i],H[j,i+1],H[j+1,i],H[j+1,i+1]
    y=a+(b-a)*fx+(c-a)*fz+np.maximum(0,fx+fz-1)*(d-b-c+a)
    # The landing transitions behind the solid side return. Hold the measured side apron.
    x=(q[:,0]-ox)*dx+(q[:,1]-oz)*dz-1.35
    d=-(q[:,0]-ox)*dz+(q[:,1]-oz)*dx
    weight=np.minimum(np.clip((x+8)/1.7,0,1),np.clip((1.8-x)/.92,0,1))
    weight*=np.minimum(np.clip((d+1.3)/1,0,1),np.clip((10-d)/1.5,0,1))
    y+=weight*(np.interp(d,[0,4.94,5.55,7,8.5],[1.67,1.67,1.666,1.655,1.64])-y)
    # Court doorway is independent of the northeast threshold.
    m=sh.distance(sh.points(q),frame(box(57.99,23.59,63.46,26.31),True))
    return y+np.clip(1-m/2,0,1)*(.260-y)
def tris(polys):
    parts=sh.get_parts(sh.constrained_delaunay_triangles(polys))
    parts=parts[sh.area(parts)>1e-7]
    return sh.get_coordinates(sh.orient_polygons(parts,exterior_cw=True)).reshape(-1,4,2)[:,:3]
def tiles(g):
    xx,zz=np.meshgrid(np.arange(-165,275,2),np.arange(149,273,2))
    cells=sh.box(xx.ravel(),zz.ravel(),xx.ravel()+2,zz.ravel()+2)
    sh.prepare(g)
    cells=cells[sh.intersects(g,cells)]
    return tris(sh.intersection(cells,g)).reshape(-1,2)
out=[]
def emit(name,layer,mat,points,colors=None):
    # Use shared vertices per material. Avoid zero-area triangles after float32 export.
    origin=[0,0,0]
    if name.startswith('Paths / A '):
        # Use the plaza mesh's original local coordinates at the raised boundary.
        origin=next(n['translation'] for n in model['nodes'] if n['name']=='Paths / Walks and forecourts')
    coords=np.asarray(np.asarray(points).reshape(-1,3)-origin,dtype='<f4')
    if colors is not None: coords=np.c_[coords,np.asarray(colors,dtype='<f4').reshape(-1,3)]
    unique,rev=np.unique(coords,axis=0,return_inverse=True)
    idx=rev.reshape(-1,3)
    a,b,c=unique[idx,:3].transpose(1,0,2)
    idx=idx[np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-7]
    assert np.isfinite(unique).all() and len(idx)
    k='build/p'+str(len(out))
    np.ascontiguousarray(unique[:,:3],dtype='<f4').tofile(k+'.xyz')
    if colors is not None: np.ascontiguousarray(unique[:,3:]*255,dtype='u1').tofile(k+'.rgb')
    idx.astype('<u4').tofile(k+'.idx')
    out.append(dict(name=name,layer=layer,material=mat,file=k,origin=origin,color=colors is not None,triangles=len(idx)))
def surface(name,key,g):
    q=tiles(g)
    y=grade(q)
    if key in ['Asphalt','Stripe']:
        y-=.044
    emit(name,'Terrain',key,np.c_[q[:,0],y,q[:,1]])
# Cut both landing grids into the sheet rather than overlapping a second paved surface.
zone=sh.set_precision(zones['Piazza'],0)
streetSheets=[]
cuts=[-8,-6.3,-3.55,-1.35,.88,1.8]
for a,b in zip(cuts,cuts[1:]):
    for m,n in zip([-.48,-.25,0,.18,2,4.94,5.55,7,8.5],[ -.25,0,.18,2,4.94,5.55,7,8.5,10]):
        streetSheets.append(apron(a,m,b,n))
sheets=[]
courtPad=frame(box(58,23.6,63.45,26.3),True)
for part in [*streetSheets,courtPad,court-courtPad]:
    sheets.append(tiles(part))
# Subtract the rings with their individual tie vertices at full precision.
# This also avoids rounding sub-centimetre joints to the 5 mm GIS snap grid.
cut=sh.union_all([*streetSheets,court])
sheets.append(tiles(zone-cut))
q=np.vstack(sheets)
emit('Paths / Student Center plazas','Paths','Piazza',np.c_[q[:,0],grade(q),q[:,1]])
for key,material in [('Asphalt','Roadway'),('Stripe','Painted lines'),('CurbSouth','Curb'),('WalkSouth','Walkways'),('ApronSouth','Parking'),('GrassSouth','Lawns')]:
    surface('Terrain / South '+material,key,zones[key])
# Vertical material returns at road and site edges.
def skirts(lines,bottom,top,name,key):
    quads=[]
    for r in lines:
        p=np.asarray(sh.segmentize(r,1).coords)
        if len(p)<2: continue
        h=grade(p)
        a=np.c_[p[:,0],bottom(h),p[:,1]]
        b=np.c_[p[:,0],top(h),p[:,1]]
        quads.extend([np.stack([a[:-1],b[:-1],b[1:]],1),np.stack([a[:-1],b[1:],a[1:]],1)])
    emit(name,'Terrain',key,np.concatenate(quads))
skirts(sh.get_parts(road.boundary),lambda h:h-.07,lambda h:h,'Terrain / South curb faces','CurbSouth')
skirts([LineString([(-165,149),(-165,273),(275,273),(275,149)])],lambda h:np.full_like(h,-5.8),lambda h:h,'Terrain / South cut','Plinth')
# Join the southern cut and the different road / walk offsets of the previous mesh.
skirts([LineString([(-165,149),(275,149)])],lambda h:h-.19,lambda h:h-.003,'Terrain / South seam','CurbSouth')

# Convert only the footprint of the new walk on the original triangulated ground.
# Retain every existing height, including the levels used by the A chat.
bounds=defaultdict(list)
for row in csv.DictReader(open('sources/paving.csv')):
    bounds[row['strip']].append([float(row['u']),float(row['v'])])
strips=[box(*np.min(p,axis=0),*np.max(p,axis=0)) for p in bounds.values()]
patch=frame(sh.union_all([*strips,box(-132.4,-94.33,-129.8,-71.71),
                            box(-136.65,-94.33,-108.4,-89.75),box(-136.65,-74.4,-108.4,-71.71),
                            box(-110,-90,-108.37,-74.0)]))
# Roll the last part of each walk up onto the existing raised slabs.
# Reuse each raised edge vertex verbatim, including the short bend near V -72.
theta=math.radians(36.4)
basis=np.array([[math.cos(theta),math.sin(theta)],[math.sin(theta),-math.cos(theta)]])
def street_coords(p):
    return (p[..., [0,2]]-[65,4])@basis
walk,_=read('Paths / Walks and forecourts')
wu,wv=street_coords(walk).T
slopes=[]
for inner,edge,lower,upper in [(-110.5,-108.8,-94.33,-71.71),(-134.55,-136.41,-94.33,-89.75),(-134.55,-136.41,-74.4,-71.71)]:
    outer=walk[(abs(wu-edge)<.12)&(wv>-97)&(wv<-68)]
    outer=outer[street_coords(outer)[:,1].argsort()]
    vs=street_coords(outer)[:,1]
    assert vs[0]<=lower and vs[-1]>=upper
    def at(level):
        return np.array([np.interp(level,vs,q) for q in outer.T])
    ids=(vs>lower)&(vs<upper)
    rim=np.vstack([at(lower),outer[ids],at(upper)])
    slopes.append((inner,lower,upper,rim))
    # Cut only the new paving portion. No part of the original walk is removed.
    patch_cut=frame(box(inner,lower,-107,upper) if edge>inner else box(-138,lower,inner,upper))
    # Subtract from the flat infill only, keeping the cut out of the meadow as well.
    if len(slopes)==1:infill=patch
    infill=infill-patch_cut
v,f=read('Terrain / Unclassified ground')
tri=v[f]
polys=sh.polygons(tri[:,:,[0,2]])
touch=sh.intersects(polys,patch)
old=[tri[~touch]];paving=[]
for t,g in zip(tri[touch],polys[touch]):
    for part,store in [(g-patch,old),(g&infill,paving)]:
        if part.area<1e-7: continue
        pts=tris([part]).reshape(-1,2)
        a,b,c=np.linalg.solve(np.c_[t[:,0],t[:,2],np.ones(3)],t[:,1])
        store.append(np.c_[pts[:,0],pts[:,0]*a+pts[:,1]*b+c,pts[:,1]].reshape(-1,3,3))
emit('Terrain / Unclassified ground','Terrain','Meadow',np.concatenate(old))
q=np.unique(np.concatenate(paving).reshape(-1,3),axis=0)
cu,cv=street_coords(q).T
sides=[]
for inner,lower,upper,rim in slopes:
    near=q[(abs(cu-inner)<1e-5)&(cv>=lower-.0001)&(cv<=upper+.0001)]
    near=near[street_coords(near)[:,1].argsort()]
    assert max(abs(street_coords(near)[[0,-1],1]-[lower,upper]))<1e-5
    loop=np.vstack([near,rim[::-1]])
    # Triangulate with all tie points on both sides of the strip.
    g=Polygon(loop[:,[0,2]])
    assert g.is_valid
    faces=tris([g])
    lut={tuple(r[[0,2]]):r for r in loop}
    paving.append(np.array([lut[tuple(vertex)] for vertex in faces.reshape(-1,2)]).reshape(-1,3,3))
    for i in [0,-1]:
        sides.append([near[i],rim[i],rim[i]-[0,.16,0]])
emit('Paths / A paving returns','Paths','CurbSouth',sides)
emit('Paths / A covered walks','Paths','WalkSouth',np.concatenate(paving))

# Low-poly clusters with per-vertex crown tones and retained northern branch locations.
rng=np.random.default_rng(4160)
palette=np.array([[.222,.357,.144],[.312,.434,.18],[.19,.322,.191],[.345,.443,.216],[.221,.377,.236]])
crowns=defaultdict(list); tones=defaultdict(list); trunks=defaultdict(list)
def clump(group,base,scale,tone,n):
    phi=np.arange(n)*2.39996+rng.uniform(0,6.28)
    v=1-(np.arange(n)+.5)*2/n
    r=np.sqrt(1-v*v)
    u=np.c_[r*np.cos(phi),v,r*np.sin(phi)]*rng.uniform(.85,1.16,(n,1))
    p=base+u*scale
    hull=ConvexHull(p)
    faces=hull.simplices.copy()
    a,b,c=p[faces].transpose(1,0,2)
    flip=(np.cross(b-a,c-a)*hull.equations[:,:3]).sum(1)<0
    faces[flip]=faces[flip,::-1]
    colors=(tone*(1+u[:,1,None]*.29)*rng.uniform(.91,1.09,(n,1))).clip(.02,1)
    crowns[group].append(p[faces]);tones[group].append(colors[faces])
def branch(group,a,b,r,R):
    vec=np.subtract(b,a);vec/=np.linalg.norm(vec)
    side=np.cross(vec,[1,0,0]);side/=np.linalg.norm(side)
    ang=np.arange(7)*2*np.pi/7
    ring=np.outer(np.cos(ang),side)+np.outer(np.sin(ang),np.cross(vec,side))
    u,v=a+ring*r,b+ring*R
    trunks[group].extend([np.stack([u,np.roll(u,-1,0),v],1),np.stack([v,np.roll(u,-1,0),np.roll(v,-1,0)],1)])
def tree(x,z,y,h,r,group,stem):
    tone=palette[rng.integers(len(palette))]
    height=min(h*.34,r*1.14)
    center=np.array([x,y+h-height,z])
    if stem:branch(group,[x,y-.18,z],[x,y+h*.78,z],min(.23,.061*r),.045)
    clump(group,center,[.76*r,height,.76*r],tone*1.02,20)
    theta=rng.uniform(0,6.28)
    for j in range(5):
        a=theta+j*math.tau/5
        tip=center+[r*.495*math.cos(a),rng.uniform(-.49,.19)*height,r*.495*math.sin(a)]
        if stem and j%2==0:branch(group,[x,y+h*.31,z],tip,.065,.026)
        clump(group,tip,[.53*r,.63*height,.53*r],tone*rng.uniform(.82,1.15),11)
# Original stem centers and base elevations come from the exported trunks (7-sided base).
for group in ['Trees','Trees review']:
    v,faces=read(group+' / Trunks')
    rows=[row for row in csv.DictReader(open('../phase-1a/ground/trees.csv')) if (row['quality']=='distinct')==(group=='Trees')]
    for row in rows:
        x,z=float(row['easting'])-155235,187849-float(row['northing'])
        # Locate the lower trunk near this crown. Original courtyard stems can be offset.
        near=v[np.linalg.norm(v[:,[0,2]]-[x,z],axis=1)<1.65]
        if not len(near):continue
        foot=near[near[:,1]<near[:,1].min()+.003].mean(0)
        tree(foot[0],foot[2],foot[1]+.14,float(row['p95_h_m']),float(row['r90_m']),group,False)
samples=[]
for i,(x,z,h,r,count) in enumerate(json.load(open('build/clusters.json'))):
    p=Point(x,z)
    if not lawn.contains(p) or buildings[4160].distance(p)<r*.88 or landing.distance(p)<5:continue
    if min(p.distance(g) for g in buildings.values())<r*.8: continue
    if min(275-x,x+165,273-z)<.8:continue
    y=grade(np.array([[x,z]]))[0]
    group='Trees' if count>=150 and h>4 and r>1.5 and abs(z-149)>3 else 'Trees review'
    samples.append((i,group,x+155235,187849-z,h,r,count))
    tree(x,z,y,h,r,group,True)
with open('sources/canopies.csv','w') as f:
    w=csv.writer(f);w.writerow(['cluster','layer','E','N','height_p95','radius_p85','returns']);w.writerows(samples)
for group in crowns:
    emit(group+' / Crowns',group,'Crown',np.concatenate(crowns[group]),np.concatenate(tones[group]))
    if trunks[group]:emit(group+' / Southern stems',group,'Trunk',np.concatenate(trunks[group]))
# Original running-bond pavers and fine saw cuts. World-space UVs in metres.
j,i=np.indices((512,512))
for name,n,m,base,gap in [('Piazza',8,16,[201,161,136],.023),('WalkSouth',4,4,[226,221,209],.008)]:
    y=j*m/512
    x=i*n/512+(np.floor(y)%2*.5 if n!=m else 0)
    joint=np.minimum(abs(x-x.round())/n,abs(y-y.round())/m)
    value=rng.normal(0,6 if n!=m else 2,(m,n))[y.astype(int),x.astype(int)%n]+rng.normal(0,3,x.shape)
    value-=np.clip(1-joint*n/gap,0,1)*42
    im=Image.fromarray(np.clip(value[:,:,None]+base,0,255).astype('uint8'))
    im.save('build/'+name+'.jpg',quality=90)
Path('build/patches.json').write_text(json.dumps(out,indent=2))
print(len(samples),'southern trees, triangles',sum(r['triangles'] for r in out))
# 4160 only. The GIS overlay is loaded separately and visible in orthographic plan.
outline=tris(buildings[4160]).reshape(-1,2)
Path('build/center-outline.json').write_text(json.dumps(np.c_[outline[:,0],grade(outline),outline[:,1]].tolist()))
