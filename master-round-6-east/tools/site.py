"""Trial expansion in EPSG:6526, NAVD88 metres. Do not run against a replacement master."""
from common import *
from refine import refine,subdivide
from scipy.spatial import cKDTree
from collections import defaultdict
from grounds import glb
new=defaultdict(list)
report={}
def unit(p):return p/np.linalg.norm(p)
def rect(o,u,v,x1,x2,y1,y2):
 return sh.Polygon([o+i*u+j*v for i,j in [(x1,y1),(x2,y1),(x2,y2),(x1,y2)]])
def faces(polys):
 g=sh.get_parts(sh.constrained_delaunay_triangles(polys))
 g=g[sh.area(g)>1e-9]
 return sh.get_coordinates(g).reshape(-1,4,2)[:,:3]
def store(key,tri,m):
 if not len(tri):return
 p=tri.copy()
 p[:,:,0]-=155235;p[:,:,1]=187849-p[:,:,1];p[:,:,2]-=35
 p=p[:,:,[0,2,1]].astype('<f4')
 vert,idx=np.unique(p.reshape(-1,3),axis=0,return_inverse=True)
 idx=idx.reshape(-1,3)
 a,b,c0=vert[idx].transpose(1,0,2)
 n=np.cross(b-a,c0-a)
 flip=n[:,1]<0
 idx[flip]=idx[flip,::-1];n[flip]*=-1
 keep=n[:,1]>1e-9
 idx=idx[keep];n=n[keep]
 norm=np.zeros_like(vert)
 for i in range(3):np.add.at(norm,idx[:,i],n)
 norm[np.linalg.norm(norm,axis=1)==0]=[0,1,0]
 norm/=np.linalg.norm(norm,axis=1)[:,None]
 attrs={'POSITION':vert,'NORMAL':norm,'indices':idx.astype('<u4').ravel()}
 if m in ('Piazza','WalkSouth'):
  attrs['TEXCOORD_0']=(vert[:,[0,2]]@np.array([[c,-s],[s,c]])/(1.8 if m=='Piazza' else 5.2)).astype('<f4')
 spec={'material':m}
 for k,z in attrs.items():
  name=key.replace(' / ','-').replace(' ','_')+'-'+k+'.bin'
  z.tofile(here/'build'/name)
  spec[k]=name
 report[key]=spec
 print(key,len(idx),flush=True)
def zone(u,v,mid,half,depth,h,outer,kind):
 return dict(center=mid,u=u,v=v,w=half,d=depth,h=h,outer=outer,kind=kind,poly=rect(mid,u,v,-half,half,-.22,depth))
banks=[]
for label in ['Dining','Club']:
 rr=[r for r in data(4176,'proposed-ties') if r['entry']==label]
 def at(axis,i):return [r for r in rr if r['axis']==axis][i]
 mid=en(at('center',0));u=unit(en(at('right',0))-mid);v=unit(en(at('center',-1))-mid)
 z=zone(u,v,mid,np.linalg.norm(en(at('right',0))-mid),float(at('center',-1)['outward']),float(at('center',0)['trial_H']),[float(at(x,-1)['trial_H']) for x in ['left','center','right']],label)
 banks.append(z)
bb={r['control']:en(r) for r in data(4145,'ties') if r['zone']=='NE'}
landing=sh.Polygon([bb[k] for k in ['landing_L','landing_R','back_R','back_L']])
bu=unit(bb['landing_R']-bb['landing_L']);bv=unit(bb['landing_L']-bb['back_L']);bo=(bb['landing_L']+bb['landing_R'])/2
beck=rect(bo,bu,bv,-3.735,3.735,0,2.25)
def mix(dist,span):return np.clip(1-dist/span,0,1)
def bankgrade(xy,h):
 for z in banks:
  rel=xy-z['center'];u,v=rel@z['u'],rel@z['v']
  blend=mix(np.maximum(abs(u)-z['w'],0),1.15)*mix(np.maximum(-v-.22,0),.8)*mix(np.maximum(v-z['d'],0),.42)
  goal=z['h']+(np.interp(u,[-z['w'],0,z['w']],z['outer'])-z['h'])*np.clip((v-1.6)/(z['d']-1.6),0,1)
  h+=blend*(goal-h)
 rel=xy-bo;u,v=rel@bu,rel@bv
 blend=mix(np.maximum(abs(u)-3.738,0),1.18)*mix(np.maximum(v,0),2.25)*mix(np.maximum(-v-1.51,0),.45)
 return h+blend*(37.895-h)
# Split existing surface triangles along the entry outlines, preserving original grade away from them.
cuts=[(landing,None),(beck,'WalkSouth')]+[(q['poly'],'Piazza') for q in banks]
mask=sh.union_all([g for g,m in cuts])
near=mask.buffer(1.65)
levels=[]
for name,attr,idx in glb(host,lambda n:n in ['Terrain / South Lawns','Terrain / South Walkways']):
 if name=='Paths / Student Center plazas':continue
 old='Lawn' if name.endswith('Lawns') else 'WalkSouth'
 p=attr['POSITION'][:,[0,2,1]]*[1,-1,1]+[155235,187849,35]
 t=p[idx];poly=sh.polygons(t[:,:,:2]);sel=sh.intersects(poly,near)
 layers=defaultdict(list);layers[old].append(t[~sel])
 for i in np.flatnonzero(sel):
  if poly[i].area<1e-8:layers[old].append(t[i:i+1]);continue
  a=t[i];ref=a[0,:2];coef=np.linalg.solve(a[1:,:2]-ref,a[1:,2]-a[0,2])
  parts=[(poly[i].difference(mask),old)]+[(poly[i].intersection(g),m) for g,m in cuts if m]
  for g,m in parts:
   if g.area<1e-8:continue
   # Subdivide before evaluating the local grade. Extra boundary vertices lie on original edges.
   g=sh.segmentize(g,.38)
   raw=faces([g])
   xy=raw.reshape(-1,2)
   h=bankgrade(xy,(xy-ref)@coef+a[0,2])
   layers[m].append(np.c_[xy,h].reshape(-1,3,3))
 store(name,np.vstack(layers.pop(old)),old)
 for m,sets in layers.items():new[m].extend(sets)

# The Business School controls are in its own site frame, along the road and across it.
rr=data(4181,'road')
r0=rr[0];u=unit(np.array([float(r0['high_E'])-float(r0['low_E']),float(r0['high_N'])-float(r0['low_N'])]));v=np.array([-u[1],u[0]])
origin=np.array([float(r0['low_E']),float(r0['low_N'])])-40.5*u+6*v
rbs=[]
for tag in ['Lobby_W','Lobby_E','End_SW','End_NE']:
 rows=[r for r in data(4181,'contacts') if r['group']==tag]
 mid=en(rows[0]);uv=unit(en(rows[2])-en(rows[1]));vv=unit(en(rows[3])-mid)
 h=float(rows[0]['H'])
 rbs.append((mid,uv,vv,h))
supports=[(np.array([float(r['foot_E']),float(r['foot_N'])]),float(r['seat_H'])) for r in data(4181,'supports')]
# Ground from nearby survey cells, limited inverse-distance blending across gaps.
with rasterio.open(terrain/'ground.tif') as f:
 H=f.read(1);r,k=np.where(H!=-9999)
 src=np.stack([154930.5+k,187759.5-r],axis=1);obs=H[r,k].astype(float)
tree=cKDTree(src)
edge=read(terrain/'join.csv')
def sample(xy):
 d,ix=tree.query(xy,k=9)
 w=1/(d*d+.125)
 h=refine(xy,np.sum(obs[ix]*w,1)/w.sum(1))
 # In the covered section follow the provisional road profile. Hold supports independently.
 x,y=((xy-origin)@np.array([u,v]).T).T
 wt=mix(abs(x-46.25)-5.75,4)*mix(np.maximum(-6-y,y-26),6)
 h+=(np.interp(y,[float(a['Y']) for a in rr],[float(a['proxy_H']) for a in rr])-h)*wt
 for center,z in supports:
  h+=mix(np.linalg.norm(xy-center,axis=1)-.49,.94)*(z-h)
 for mid,uu,vv,z in rbs:
  a,b=(xy-mid)@uu,(xy-mid)@vv
  w=mix(abs(a)-1.36,1.15)*mix(np.maximum(-.3-b,b-1.4),1.5)
  h+=w*(z-.015*np.maximum(b,0)-h)
 # Match the live edges on all three sides.
 x,y=xy.T
 for i,(line,xx,sep) in enumerate([(edge[:441],x,np.hypot(x-np.clip(x,155070,155510),y-187576)),([edge[0]]+edge[441:565],y,np.hypot(x-155070,y-np.clip(y,187576,187700))),([edge[440]]+edge[565:],y,np.hypot(x-155510,y-np.clip(y,187576,187700)))]):
  height=np.interp(xx,[float(a['N' if i else 'E']) for a in line],[float(a['master_H']) for a in line])
  h+=mix(sep,1.9)*(height-h)
  if i==0:hold=(sep<1e-5,height)
 h[hold[0]]=hold[1][hold[0]]
 return h
left,right,bottom,top=154950,155600,187312,187700
domain=sh.box(left,bottom,right,top).difference(sh.box(155070,187576,155510,187710))
def local(points):return np.array(points)+[155000,187000]
def line(points,r):return sh.LineString(local(points)).buffer(r,quad_segs=12)
def lot(points):return sh.Polygon(local(points))
# Trial limits interpreted on the cached NJ 2025 aerial mosaic, respecting the open span.
circle=sh.Point(154991.6,187553.1)
island=circle.buffer(11.6,quad_segs=24)
road=sh.union_all([circle.buffer(21.8,quad_segs=28),
 sh.LineString([origin+46.25*u+t*v for t in [-19,184]]).buffer(5.75),
 line([(-57,607),(-26,585),(-17,571),(-12,564)],5),
 line([(5,538),(33,527),(55,515),(121,468),(255,372),(290,342),(345,302)],5),
 line([(124,468),(164,518),(184,536)],3.6),
 line([(196,531),(229,511),(278,476),(288,450),(234,382)],3.35),
 line([(304,332),(370,423),(383,417),(396,434)],3.45),
 # Joyce Kilmer, the turnaround near the Towers and the Lucy Stone service loop.
 line([(483,678),(520,652),(573,616),(608,605)],7.2).intersection(sh.box(155510,187560,155610,187710)),
 line([(526,645),(516,625),(510,612),(507,598),(498,585),(489,577),(487,567),
       (488,558),(493,551),(506,542),(516,537),(524,538),(531,546)],3.2),
 line([(500,588),(502,575),(509,566),(531,550),(563,526),(572,519),(576,507),
       (577,502),(572,495),(561,491),(548,489)],3.0),
 line([(577,502),(585,506),(605,492)],2.8),
 line([(376,407),(399,410),(415,415)],3.8)]).difference(island)
pavement=sh.union_all([lot([(150,518),(170,545),(177,542),(195,565),(222,546),(200,514),(177,527),(167,514)]),
 lot([(199,506),(211,531),(238,515),(241,509),(277,477),(265,472),(227,499)]),
 lot([(387,424),(402,445),(445,413),(435,396),(414,409),(399,407)]),
 lot([(244,393),(295,460),(356,415),(303,345),(296,341),(251,373)]),
 lot([(512,602),(518,616),(549,599),(542,587)]),
 lot([(526,638),(581,606),(578,600),(522,630)]),
 lot([(542,545),(560,531),(556,526),(538,540)]),
 lot([(-54,605),(-34,597),(39,696),(30,704)]),park])
plaza=sh.union_all([rect(origin,u,v,1,40.4,1,46.3),rect(origin,u,v,52.2,87,-2,25),rect(origin,u,v,2,40.5,45,132)])
# Include explicit boundaries at sill lines, landings and support seats.
slabs=[rect(mid,uu,vv,-1.34,1.34,-.22,0) for mid,uu,vv,z in rbs]+[rect(mid,uu,vv,-1.34,1.34,0,1.2) for mid,uu,vv,z in rbs]+[sh.Point(pt).buffer(.44,quad_segs=6) for pt,z in supports]
paths=sh.union_all([walk.simplify(.07),plaza])
# A fine local grid carries entry controls. Coarser cells keep distant terrain light.
x=np.unique(np.r_[np.arange(left,right+1,3),right,155540,155070,155510,np.arange(154986,155062),np.arange(155391,155492,2)])
y=np.unique(np.r_[np.arange(bottom,top+1,3),top,187576,np.arange(187562,187631),np.arange(187395,187490,2)])
# Preserve metre stations across the entire master edge within a narrow strip.
bounds=[(left,bottom,right,187574),(left,187574,right,187576),(left,187576,155068,top),(155068,187576,155070,top),(155510,187576,155512,top),(155512,187576,right,top)]
tiles=[]
for j,(x0,y0,x1,y1) in enumerate(bounds):
 xx=np.unique(np.r_[x0,x[(x>x0)&(x<x1)],x1]);yy=np.unique(np.r_[y0,y[(y>y0)&(y<y1)],y1])

 xx0,yy0=np.meshgrid(xx[:-1],yy[:-1]);xx1,yy1=np.meshgrid(xx[1:],yy[1:])
 for l0,b0,r0,t0 in zip(xx0.ravel(),yy0.ravel(),xx1.ravel(),yy1.ravel()):
  if t0==187576 and l0>=155070 and r0<=155510:
   tiles.append(sh.Polygon([(l0,b0),(r0,b0)]+[(xx,t0) for xx in range(r0,l0-1,-1)]))
  elif b0>=187576 and r0==155070:
   tiles.append(sh.Polygon([(l0,b0)]+[(r0,yy) for yy in range(b0,t0+1)]+[(l0,t0)]))
  elif b0>=187576 and l0==155510:
   tiles.append(sh.Polygon([(r0,b0),(r0,t0)]+[(l0,yy) for yy in range(t0,b0-1,-1)]))
  else:tiles.append(sh.box(l0,b0,r0,t0))
tiles=subdivide(np.array(tiles))
pending=domain
def mesh(g,mat):
 global pending
 g=pending if mat=='Lawn' else sh.set_precision(sh.set_precision(g,.0001),0).intersection(pending)
 if g.area<1e-6:return
 pending=pending.difference(g)
 sh.prepare(g)
 sel=sh.intersects(g,tiles)
 sets=tiles[sel]
 partial=~sh.covers(g,sets)
 sets[partial]=sh.intersection(sets[partial],g)
 raw=faces(sets[sh.area(sets)>1e-8])
 if not len(raw):return
 xy,rev=np.unique(raw.reshape(-1,2),axis=0,return_inverse=True)
 h=sample(xy)
 new[mat].append(np.c_[xy,h][rev.ravel()].reshape(-1,3,3))
 print(mat,g.area,flush=True)
mesh(sh.union_all(slabs[:4]),'WalkSouth')
mesh(sh.union_all(slabs[4:]),'WalkSouth')
mesh(road,'Asphalt')
mesh(road.buffer(.17),'CurbSouth')
mesh(paths,'WalkSouth')
mesh(pavement,'ApronSouth')
mesh(domain,'Lawn')
print('open area',pending.area)
for mat,batches in new.items():
 store('Terrain / Fit '+mat,np.vstack(batches),mat)
(here/'build/parts.json').write_text(json.dumps(report,indent=2))
