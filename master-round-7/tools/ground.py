from base import *
from collections import defaultdict
D=Path('build')
def emit(key,data):
 spec={}
 for k,v in data.items():
  f=key.replace(' / ','-').replace(' ','_')+'-'+k+'.bin'
  v.astype('<u4' if k=='indices' else '<f4').tofile(D/f);spec[k]=f
 return spec
def strip(points,r):return sh.LineString(points).buffer(r,cap_style=2,join_style=1)
# In each local plan +X runs right along the elevation, +Y away from it.
B=sh.box
def beds(x,y,w,d,r=.25):return B(x-w/2+r,y-d/2+r,x+w/2-r,y+d/2-r).buffer(r,quad_segs=5)
# Follow both existing modeled path edges at the tie-in instead of a fixed width offset.
def curve(inset=0):
 rows=[(-2.52,0,2.52),(-2.26,1.3,2.59),(-2.157,2.1,2.65),
       (-2.13535,3.17993,2.65146),(-2.27860,4.29668,2.64912),
       (-2.59498,5.37725,2.64686),(-3.07665,6.39497,2.64472),
       (-3.20049,6.57629,2.64434),(-3.48993,7,2.33326)]
 return sh.Polygon([(x+inset,y) for x,y,r in rows]+[(r-inset,y) for x,y,r in reversed(rows)])
arc=curve(.24)
def edge(tag):
 if tag=='beck':return B(-4.92,.93,4.06,13.9)
 if tag=='carr':return B(-9.2,-.04,4.3,1.25).union(curve()).union(B(-8,0,4.2,2.6)).union(B(-9.6,0,-8,2.1))
def zones(tag):
 if tag=='patio':return [('Void',B(-3.54,-.10,3.54,5.62))]
 if tag=='dining':
  return [('Brick',B(-2.78,-.25,2.78,8.95)),('Concrete',B(-4.27,7.22,4.27,8.95)),('Concrete',B(-3.04,-.18,3.04,8)),('Mulch',sh.union_all([beds(i*3.81,4.67,1.57,4.62,.47) for i in [-1,1]]))]
 if tag=='club':
  return [('Brick',B(-3.22,-.15,3.22,7.77)),('Concrete',B(-3.52,0,3.52,7.77)),('Mulch',sh.union_all([beds(i*4.68,3.74,2.26,5.98,.60) for i in [-1,1]]))]
 if tag=='beck':
  return [('Mulch',beds(3.72,10.8,2.4,6.35,.92)),('Mulch',beds(-5.48,11,1.69,6.1,.44)),('Brick',B(-3.43,1.15,3.18,13.7)),('Concrete',B(-4.6,1.18,3.99,13.7))]
 if tag=='carr':
  return [('Brick',arc),('Concrete',edge(tag)),('Mulch',beds(-5.28,3.95,4.43,2.64,.92))]
def h(tag,q,z):
 x,y=q.T
 # Smoothly join projected profiles back to the unaltered terrain.
 if tag=='beck':
  f=np.minimum.reduce([(x+5.6)/1.4,(5.24-x)/1.22,(y+.1)/1.26,(10-y)/4]).clip(0,1)
  return z+f*(37.895-.015*np.maximum(y-1.38,0)-z)
 if tag=='carr':
  f=np.minimum.reduce([(x+10.4)/1.38,(5.9-x)/1.67,(y+.96)/.94,(5.2-y)/3.7]).clip(0,1)
  return z+f*(35.65-.004*np.maximum(y,0)+.13*np.minimum(y,0)-z)
 return z
def pieces(g):
 return [np.array(u.exterior.coords)[:3] for u in sh.get_parts(sh.constrained_delaunay_triangles(g)) if u.area>2.e-9]
if __name__=='__main__':
 changes={};patches=defaultdict(list);masks={};oldarea=0
 for tag in frames:
  zones2=zones(tag);mask=sh.union_all([m for k,m in zones2]);cells=[]
  for k,m in zones2:
   cells.append((k,m.intersection(mask)));mask=mask.difference(m)
  masks[tag]=cells
 for name,ats,idx in glb(host,select):
  if any(k in name for k in ['Asphalt','Curb','Apron','4160']):continue
  p=ats['POSITION'];remaining=np.ones(len(idx),bool)
  extras=defaultdict(list)
  for tag in frames:
   q=loc(tag,p[:,[0,2]])
   masks2=masks[tag];boundary=sh.union_all([m for k,m in masks2])
   bb=boundary.bounds
   subset=np.flatnonzero(remaining&(q[idx].max(1)>np.array(bb[:2])-5).all(1)&(q[idx].min(1)<np.array(bb[2:])+5).all(1))
   pts=sh.polygons(q[idx[subset]])
   # Split around profile breaks so the grade matches at boundaries.
   ranges={'beck':([-5.6,-4.2,4.02,5.24],[-.1,1.16,1.38,6,10]),'carr':([-10.4,-9.02,4.23,5.9],[-.96,-.02,0,1.5,5.2])}
   target=boundary
   if tag in ranges:
    X,Y=ranges[tag];target=target.union(B(X[0],Y[0],X[-1],Y[-1]))
   for j,poly in zip(subset,pts):
    if not target.intersects(poly) or poly.area<1e-9:continue
    ids=idx[j];remaining[j]=False
    a=np.linalg.inv(np.c_[q[ids],np.ones(3)])
    regions=[(k,poly.intersection(m)) for k,m in masks2 if poly.intersects(m)]
    regions.append(('old',poly.difference(boundary)))
    total=0
    for k,g in regions:
     if g.area<1e-9:continue
     total+=g.area
     if k=='Void':
      oldarea+=g.area;continue
     polys=[g]
     if tag in ranges:
      for ax,vs in enumerate(ranges[tag]):
       for val in vs:
        if g.bounds[ax]<val<g.bounds[2+ax]:
         rect=B(-1000,-1000,val,1000) if ax==0 else B(-1000,-1000,1000,val)
         polys=[u for part in polys for u in [part.intersection(rect),part.difference(rect)] if u.area>1.e-9]
     for u in polys:
      for tri in pieces(u):
       if np.linalg.det(tri[:2]-tri[2])>0:tri=tri[::-1]
       w=np.c_[tri,np.ones(3)]@a
       v=w@p[ids];v[:,1]=h(tag,tri,v[:,1]+35)-35
       if k=='old':
        for f,arr in ats.items():extras[f].append(v if f=='POSITION' else w@arr[ids])
       else:patches[tag,k].append(v)
    assert abs(total-poly.area)<1e-6,(tag,name,total,poly.area)
  if remaining.all():continue
  new={k:np.vstack([v,np.array(extras[k]).reshape(-1,v.shape[1])]) for k,v in ats.items()}
  ix=np.vstack([idx[remaining],np.arange(len(p),len(new['POSITION'])).reshape(-1,3)])
  used,ix=np.unique(ix.ravel(),return_inverse=True)
  new={k:v[used] for k,v in new.items()}
  if 'NORMAL' in new:new['NORMAL']/=np.linalg.norm(new['NORMAL'],axis=1)[:,None]
  changes[name]=emit(name,dict(**new,indices=ix))
  print(name,sum(~remaining))
 assert abs(oldarea-7.08*5.72)<.001,oldarea
 areas={}
 for (tag,k),vals in patches.items():
  key='Site7 / '+tag+' '+k
  v=np.array(vals).astype('f')
  n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);valid=n[:,1]>1e-9
  n=n[valid];v=v[valid];areas[key]=float(n[:,1].sum()/2)
  norm=np.repeat(n/np.linalg.norm(n,axis=1)[:,None],3,axis=0)
  v=v.reshape(-1,3)
  uv=loc(tag,v[:,[0,2]])/(1.6 if k=='Brick' else 3.2)
  changes[key]=emit(key,dict(POSITION=v,NORMAL=norm,TEXCOORD_0=uv,indices=np.arange(len(v))))|dict(material=k)
 print(areas)
 assert abs(sum(val for k,val in areas.items() if 'carr' in k)-sh.union_all([m for k,m in masks['carr']]).area)<.01
 Path('build/ground.json').write_text(json.dumps(changes))
 Path('assets/areas.json').write_text(json.dumps(dict(patio_cut=oldarea,patches=areas),indent=2))
