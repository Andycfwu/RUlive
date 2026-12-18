from core import *
from scipy.spatial import cKDTree
from shapely import Polygon as poly,box as B
# Ground is preserved under each paving substitution except at the seating arc and the shade stair.
# Behind the courses the topsoil drops to the observed rain garden.
cloud=np.load('build/cloud.npy')
p=cloud[(np.linalg.norm(cloud[:,:2]-C,axis=1)<24)&(cloud[:,2]<37.1)&(cloud[:,2]>34.6)]
r=np.linalg.norm(p[:,:2]-C,axis=1);angles=np.degrees(np.arctan2(*(p[:,:2]-C).T[::-1]))
samples=(r<12.74)|(r>15.66)
tree=cKDTree(p[samples,:2]);z=p[samples,2]
def project(q):
 r=np.linalg.norm(q-C,axis=1);a=np.degrees(np.arctan2(*(q-C).T[::-1]))
 R=np.where((a>-92)&(a<63),np.where(r<13.27,np.minimum(r,12.4),np.maximum(r,15.95)),r)
 pt=C+unit(a)*R[:,None]
 val=np.median(z[tree.query(pt,k=14)[1]],axis=1)
 return np.where((r>12.55)&(r<13.3)&(a>=-87)&(a<=55),np.minimum(val,36.445),val)
def profile(q):
 r=np.linalg.norm(q-C,axis=1);ang=np.degrees(np.arctan2(*(q-C).T[::-1]))
 return np.minimum.reduce([(20.5-r)/3.8,(ang+109)/16,(77-ang)/17]).clip(0,1)
# Mark the grade break under the solid stone wall, then the radial concrete apron.
breaks=ring(13.105,13.55,-92,62)
fan=ring(13.3,17.95,-87,56)
end=C+unit(54)*13.51
garden=poly(np.vstack([arc(13.32,-88,54),[227.2,653.8],[222.4,630.0],[224.0,625.0],[229.4,626.0]]))
trail=path([[229.3,624.6],[229.75,629.2],[230.95,633.8],[233.0,637.6],[236.9,643.1],[238.76,645.65]],3.25)
g=poly([(238.9,622.5),(232.7,622.5),(225.8,618.1),(217,615.75),(206.1,612.6),(200.3,605.4),(208,600.6),(217.4,600.5),(220,601)])
bed=poly([(276,596.5),(289.2,595.4),(306,601.4),(291,613.3),(285,614.5),(278,611),(274,601)])
zones=[
 ('Brick',boxN(-103.13,-137.4,-94.43,-132.24),3),
 ('Hatch',coverpoly(4.8,5.45),0),('Aggregate',coverpoly(6.2,6.8).union(trail),0),
 ('Radial',fan,0),('Soil',garden,1),
 ('Soil',g.union(bed).buffer(-.45).buffer(.45),1),
 ('Plaza',path([[249.6,648.4],[269,675.1],[284,695.7]],4.4).union(path([[246,653],[179,701]],9.2)).union(path([[239,628],[172,615.4]],6.7)).union(path([[240,627],[216,595]],3.65)),2),
 ('Plaza',path([[248.5,636],[253.4,628],[272,615.15],[294,599]],8.4),2),
 ('Plaza',sh.Point(246,638).buffer(16),2),
 ('Brick',path([[245,622.4],[279.45,598],[288.25,591.8]],7.58),2),
 # Field 0994. Reserve a continuous concrete walk on the lawn side of the café.
 ('Soil',sh.union_all([boxN(u-.81,v-1.17,u+.81,v+1.17) for u,v in diner_trees]),3),
 ('Brick',boxN(-107.15,-129,-104.1,-109.0),3),
 ('Plaza',boxN(-104.1,-133.25,-102.02,-99),3),
 ('Soil',boxN(-102.02,-128.5,-101.07,-110.2).union(boxN(-102.02,-106.8,-100.5,-102.6)),3),
 ('Plaza',boxN(-110.5,-133.25,-98,-99),4),
 ('Soil',boxN(-86,-130.7,-82.72,-102.5),5)]
zones=[(k,g.buffer(0),t) for k,g,t in zones]
allowed={0:['Terrain / South Walkways','Terrain / South Lawns','Paths / Student Center plazas'],1:['Terrain / South Lawns'],2:['Terrain / South Walkways','Paths / Student Center plazas'],3:['Terrain / Planting and lawns','Paths / Walks and forecourts'],4:['Paths / Walks and forecourts'],5:['Terrain / Planting and lawns']}
if __name__=='__main__':
 changes={};patch=defaultdict(list);previous=0;after=0
 for name,ats,idx in glb(host,lambda n:n in {v for vs in allowed.values() for v in vs}):
  plan=[];allg=poly()
  for k,g,t in zones:
   if name not in allowed[t]:continue
   diff=g.difference(allg);allg=allg.union(g)
   if diff.area>0:plan.append((k,diff))
  south=name in allowed[0]
  if south:allg=allg.union(sh.Point(C).buffer(21))
  else:allg=allg.union(boxN(-104.5,-138.25,-93.35,-130.65))
  xyz0=en(ats['POSITION']);f=xyz0[idx];pg=sh.polygons(f[:,:,:2])
  remaining=~sh.intersects(pg,allg)|(sh.area(pg)<1e-8)
  extras=defaultdict(list)
  for j in np.flatnonzero(~remaining):
   face=pg[j];ids=idx[j];t=f[j]
   previous+=face.area
   tr=np.linalg.inv(np.c_[t[:,:2],np.ones(3)])
   regions=[];u=face
   for k,g in plan:
    if g.intersects(u):
     regions.append((k,g.intersection(u)));u=u.difference(g)
    if u.is_empty:break
   regions.append(('old',u))
   for k,g in regions:
    if g.area<1.e-9:continue
    parts=[g]
    if south and breaks.intersects(g):parts=[g.intersection(breaks),g.difference(breaks)]
    if not south and g.intersects(boxN(-104.5,-138.25,-93.35,-130.65)):
     for axis,vs in enumerate([[-104.5,-103.13,-94.43,-93.35],[-138.25,-137.4,-136.98,-135.94,-132.24,-130.65]]):
      for val in vs:
       b=boxN(-500,-500,val,500) if axis==0 else boxN(-500,-500,500,val)
       parts=[u for t0 in parts for u in (t0.intersection(b),t0.difference(b)) if u.area>1e-8]
    for part in parts:
     tri=sh.get_parts(sh.constrained_delaunay_triangles(part));tri=tri[sh.area(tri)>1e-9]
     if not len(tri):continue
     after+=sh.area(tri).sum()
     a=sh.get_coordinates(tri).reshape(-1,4,2)[:,:3]
     flip=np.linalg.det(a[:,:2]-a[:,2:])<0;a[flip]=a[flip,::-1]
     xy=a.reshape(-1,2);w=np.c_[xy,np.ones(len(xy))]@tr
     point=w@t
     if south:
      weight=profile(xy)
      if weight.any():point[:,2]+=weight*(project(xy)-point[:,2])
     else:
      x,y=street(xy).T
      wgt=np.minimum.reduce([(x+104.5)/1.37,(-93.35-x)/1.08,(y+138.25)/.85,(-130.65-y)/1.59]).clip(0,1)
      pad=np.interp(y,[-137.40,-136.98,-135.94,-132.24],[35.66,35.66,35.17,35.15])
      point[:,2]+=wgt*(pad-point[:,2])
     if k=='old':
      for attr,arr in ats.items():extras[attr].append(xyz(point) if attr=='POSITION' else w@arr[ids])
     else:patch[k].append(point)
  if not extras:continue
  new={k:np.vstack([v,*extras[k]]) for k,v in ats.items()}
  ix=np.vstack([idx[remaining],np.arange(len(xyz0),len(new['POSITION'])).reshape(-1,3)])
  used,ix=np.unique(ix.ravel(),return_inverse=True);new={k:v[used] for k,v in new.items()}
  if 'NORMAL'in new:new['NORMAL']/=np.linalg.norm(new['NORMAL'],axis=1)[:,None]
  changes[name]=emit(name,dict(**new,indices=ix));print(name,len(ids),sum(~remaining))
 assert abs(after-previous)<.001,(after,previous)
 areas={}
 for k,points in patch.items():
  key='Commons / '+k
  p=np.vstack(points);v=xyz(p).astype('f').reshape(-1,3,3)
  n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);mask=n[:,1]>1e-9
  areas[k]=float(n[mask,1].sum()*.5)
  n=n[mask];v=v[mask].reshape(-1,3)
  uv=street(en(v)[:,:2])/dict(Radial=1,Plaza=5.8,Brick=1.62,Soil=2.4,Hatch=5,Aggregate=1.2)[k]
  if k=='Radial':
   q=en(v)[:,:2]-C
   uv=np.c_[np.arctan2(q[:,1],q[:,0])/(np.pi/5),(np.linalg.norm(q,axis=1)-15.19)/5.6]
  changes[key]=emit(key,dict(POSITION=v,NORMAL=np.repeat(n/np.linalg.norm(n,axis=1)[:,None],3,axis=0),TEXCOORD_0=uv,indices=np.arange(len(v))))|dict(material=k)
 print(areas)
 Path('assets/areas.json').write_text(json.dumps(dict(source_area=previous,split_area=after,patches=areas),indent=2))
 Path('build/ground.json').write_text(json.dumps(changes))
