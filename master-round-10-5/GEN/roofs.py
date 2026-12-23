"""One compact ridge, shed or roof step per shell, supported by class 6 returns.
The scalar GEO estimate remains the LOD 0 datum. Never extrapolate from a tiny crop."""
import json
from pathlib import Path
import numpy as np,shapely as sh

def classified(campus,root,center,get,sha):
 meta=root/campus/'provenance.json'
 if not meta.exists():return None
 tiles=[]
 for record in json.loads(get(meta))['inputs']:
  f=Path(record['path'])
  if not f.exists():return None
  import io
  b=get(f)
  assert sha(b)==record.get('crop_sha256',record.get('sha256'))
  a=np.load(io.BytesIO(b))
  roof=a[a[:,3]==6,:3].astype(float)
  roof[:,:2]+=([155000,187000] if campus=='livingston' else center)
  tiles.append(roof)
 if not tiles:return None
 p=np.vstack(tiles)
 # Per 1 m bin, median, with stable cell indices independent of input ordering.
 x,y=np.floor(p[:,:2]).astype(int).T
 i=np.lexsort([p[:,2],x,y]);x,y,z=x[i],y[i],p[i,2]
 k=np.r_[0,np.flatnonzero((np.diff(x)!=0)|(np.diff(y)!=0))+1];n=np.diff(np.r_[k,len(i)])
 return np.c_[x[k]+.5,y[k]+.5,(z[k+n//2]+z[k+(n-1)//2])/2]

def samples(cloud,poly):
 if cloud is None:return np.empty((0,3))
 x,y,X,Y=poly.bounds
 a=cloud[(cloud[:,0]>x)&(cloud[:,0]<X)&(cloud[:,1]>y)&(cloud[:,1]<Y)]
 return a[sh.contains_xy(poly.buffer(-.75),a[:,0],a[:,1])]
def loss(e):return float(np.minimum(abs(e),4.).mean())

def fit(poly,xyz,dim):
 ref=dim['roof'];z=xyz[:,2]
 none=dict(form='flat',cells=len(z))
 if len(z)<max(30,.40*poly.area) or dim['roof_rule']!='GEO heights' or len(sh.get_parts(poly))>1:return none
 box=np.asarray(poly.minimum_rotated_rectangle.exterior.coords)
 allxy=sh.get_coordinates(poly);axes=np.diff(box[:3],axis=0)
 floor=max(dim['grade'],dim['raster_high'] or dim['grade'])+2.5
 default=loss(z-ref)
 if default<.27:return none
 candidates=[]
 # Consider the dominant straight wall as well as the envelope. Irregular
 # multi-wing plans can have a bounding box skewed far from the building.
 edges=np.diff(np.asarray(poly.exterior.coords),axis=0)
 long=edges[np.argmax(np.linalg.norm(edges,axis=1))]
 long=long/np.linalg.norm(long)
 if max(abs(axes@long)/np.linalg.norm(axes,axis=1))<.996:
  axes=np.vstack([axes,long,[-long[1],long[0]]])
 for a in axes:
  a=a/np.linalg.norm(a);pivot=box[0]
  t=(xyz[:,:2]-pivot)@a;ext=(allxy-pivot)@a
  if np.ptp(t)<.72*np.ptp(ext):continue
  def add(kind,model,h0,h1,station):
   if min(h0,h1)<floor or max(h0,h1)>ref+9:return
   candidates.append(dict(form=kind,axis=a.tolist(),origin=pivot.tolist(),station=float(station),h0=float(h0),h1=float(h1),error=loss(z-model),flat_error=default,cells=len(z)))
  for pct in np.arange(.15,.87,.05):
   x=np.quantile(t,pct);left=t<x
   if min(left.sum(),(~left).sum())<max(15,.12*len(z)):continue
   lo,hi=np.median(z[left]),np.median(z[~left])
   if 1.0<abs(hi-lo)<23 and min(np.mean(abs(z[left]-lo)<1.2),np.mean(abs(z[~left]-hi)<1.2))>.51:
    add('step',np.where(left,lo,hi),lo,hi,x)
  # Three terraces only with direct support in every band. Search a small
  # set of split stations using sorted slices and cached interval statistics.
  if len(z)>280 and default>.6:
   ix=np.argsort(t);T=t[ix];Z=z[ix]
   cuts=[0]+sorted(set(int(np.searchsorted(T,q)) for q in np.quantile(t,np.arange(.10,.91,.05))))+[len(t)]
   def band(i,j):
    part=Z[i:j]
    if len(part)<max(50,.095*len(Z)):return
    h=float(np.median(part))
    if not floor<h<ref+9 or (abs(part-h)<1.2).mean()<.55:return
    return h,float(np.minimum(abs(part-h),4).sum())
   bins={(i,j):band(i,j) for i in cuts for j in cuts if i<j}
   for left in cuts[1:-1]:
    for right in cuts[1:-1]:
     if right<=left:continue
     triplet=[bins[0,left],bins[left,right],bins[right,len(Z)]]
     if not all(triplet):continue
     hs,losses=zip(*triplet);err=sum(losses)/len(Z)
     if min(abs(np.diff(hs)))<1. or err>.70*default:continue
     stations=[float((T[j-1]+T[j])/2) for j in (left,right)]
     candidates.append(dict(form='terraces',axis=a.tolist(),origin=pivot.tolist(),station=stations[0],stations=stations,heights=hs,h0=min(hs),h1=max(hs),error=err,flat_error=default,cells=len(z)))
  mid=(ext.min()+ext.max())*.5
  for kind,u in [('shed',t-mid),('gable',-abs(t-mid))]:
   x=np.c_[np.ones(len(z)),u];use=np.ones(len(z),bool)
   for _ in range(3):
    intercept,slope=np.linalg.lstsq(x[use],z[use],rcond=None)[0]
    model=intercept+slope*u;err=abs(model-z);use=err<=max(.5,np.quantile(err,.78))
   if kind=='gable' and slope<=0:continue
   if not .065<=abs(slope)<=.92 or np.mean(err<.40)<.7:continue
   if kind=='gable' and min((t<mid).mean(),(t>mid).mean())<.28:continue
   lo=intercept-abs(slope)*np.ptp(ext)/2;hi=intercept+abs(slope)*np.ptp(ext)/2 if kind=='shed' else intercept
   if hi-lo<1.:continue
   prev=len(candidates);add(kind,model,lo,hi,mid)
   if len(candidates)>prev:candidates[-1].update(intercept=float(intercept),slope=float(slope))
 if not candidates:return none
 best=min(candidates,key=lambda c:c['error']+(.18 if c['form']=='terraces' else 0))
 return best if best['error']<min(.70*default,default-.22) else none

def zones(config):
 if config['form']=='patches':
  return [(sh.transform(sh.box(*b),lambda u:u@config['axis']+config['origin']),None,(z,'roof')) for b,z in config['parts']]
 if config['form']=='flat':return []
 a=np.array(config['axis']);R=np.array((a,[-a[1],a[0]]));o=np.array(config['origin'])
 mid=config['station']
 def tile(lo,hi):return sh.transform(sh.box(lo,-1000,hi,1000),lambda p:p@R+o)
 if config['form']=='terraces':
  stops=[-1000,*config['stations'],1000]
  return [(tile(lo,hi),None,(h,'roof')) for lo,hi,h in zip(stops,stops[1:],config['heights'])]
 if config['form']=='step':
  return [(tile(-1000,mid),None,(config['h0'],'roof')),(tile(mid,1000),None,(config['h1'],'roof'))]
 def H(p):
  x=(p-o)@a-mid
  return config['intercept']+config['slope']*(-abs(x) if config['form']=='gable' else x)
 return [(tile(-1000,mid),None,(H,'roof')),(tile(mid,1000),None,(H,'roof'))]


def stepped(poly,xyz,dim):
 # Dominant axes, split by maximum absolute residual reduction. Keep a spatial holdout.
 origin=np.array(poly.centroid.coords[0])
 axis=np.diff(np.asarray(poly.minimum_rotated_rectangle.exterior.coords)[:3],axis=0)
 axis/=np.linalg.norm(axis,axis=1)[:,None]
 u=(xyz[:,:2]-origin)@axis.T
 h=xyz[:,2]; pred=np.zeros_like(h); parts=[]
 test=(np.floor(xyz[:,0]/3)+2*np.floor(xyz[:,1]/3))%5==0
 def split(idx,box,depth):
  good=idx&~test
  top=float(np.median(h[good]))
  cost=np.abs(h[good]-top).sum()
  best=None; win=max(30,.14*cost)
  if depth and good.sum()>80:
   for j in range(2):
    for v in np.arange(np.ceil(u[good,j].min())+2,u[good,j].max()-2,.5):
     left=u[:,j]<v
     a,b=h[good&left],h[good&~left]
     if min(len(a),len(b))<32:continue
     delta=cost-abs(a-np.median(a)).sum()-abs(b-np.median(b)).sum()
     if delta>win:win=delta;best=j,v,left
  if best:
   j,v,left=best
   l=box.copy();r=box.copy();l[j+2]=r[j]=v
   split(idx&left,l,depth-1);split(idx&~left,r,depth-1)
  else:
   pred[idx]=top
   parts.append([box,top])
 split(np.ones(len(h),bool),[-150,-150,150,150],4)
 print('Roof',len(parts),'holdout p90',np.quantile(abs(h[test]-dim['roof']),.9),np.quantile(abs(h[test]-pred[test]),.9),'overall p90',np.quantile(abs(h-pred),.9))
 assert np.mean(abs(h[test]-pred[test]))<np.mean(abs(h[test]-dim['roof']))
 return dict(form='patches',axis=axis.tolist(),origin=origin.tolist(),parts=parts)
