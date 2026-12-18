"""Run with phase-2/build/env/bin/python. Use --extract first."""
import csv,json,hashlib,sqlite3,datetime,sys,os
from pathlib import Path
base=Path(__file__).resolve().parent
root=base.parents[2]
cache=root/'phase-1a/cache'
os.environ['MPLCONFIGDIR']=str(base/'.mpl')
import shapely.affinity
import numpy as np, shapely as sh, pyproj, rasterio as rio, laspy
from shapely.geometry import Polygon,box
from pyproj.transformer import TransformerGroup
pyproj.datadir.append_data_dir(str(cache))
tg=TransformerGroup(3424,6526,always_xy=True)
assert tg.best_available
T=tg.transformers[0]
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
data=json.loads((cache.parent/'sources/LIV.json').read_text())
assert data['spatialReference']['latestWkid']==3424
ids=[4176,4181,4146,4153,4147,4145,4154,4152]
rings={}; polys={}
for feat in data['features']:
 k=feat['attributes']['BldgNum'];p=Polygon()
 rr=[np.array(T.transform(*np.array(r).T)).T for r in feat['geometry']['rings']]
 for r in rr:p=p.symmetric_difference(Polygon(r))
 if k in ids:assert k not in rings and len(rr)==1 and p.is_valid
 rings[k]=rr;polys[k]=p
db=sqlite3.connect('file:'+str(cache.parent/'results/plaza.gpkg')+'?mode=ro&immutable=1',uri=True)
b=sh.from_wkb(db.execute("SELECT geom FROM Rutgers_footprints WHERE block='B'").fetchone()[0][40:])
err=polys[4178].hausdorff_distance(b)
assert err<1e-6
US=1200/3937
tiles={'H8D8':'SE','I8C5':'SW','H8D12':'NE','I8C9':'NW'}
def tilepath(t):return cache if t in ['H8D8','I8C5'] else base
def extract(t):
 path=tilepath(t)/(t+'.laz')
 with laspy.open(path) as f:
  h=f.header;crs=h.parse_crs();bbox=box(*(h.mins[:2]*US),*(h.maxs[:2]*US))
  assert crs.sub_crs_list[0].to_epsg()==6527 and 'NAVD88' in crs.name and 'Geoid18 (ftUS)' in crs.name and h.global_encoding.gps_time_type==1
  parts=[];n=0;bb=[polys[k].buffer(20).bounds for k in ids if bbox.intersects(polys[k].buffer(20))]
  for q in f.chunk_iterator(500000):
   x=np.asarray(q.x)*US;y=np.asarray(q.y)*US;n+=len(x)
   mask=np.zeros(len(x),bool)
   for a,b,c,d in bb:mask|=(x>a)&(x<c)&(y>b)&(y<d)
   mask&=np.asarray(q.withheld)==0
   if mask.any():parts.append(np.c_[x[mask],y[mask],np.asarray(q.z)[mask]*US,np.asarray(q.classification)[mask],q.gps_time[mask]])
  assert n==h.point_count
  pts=np.vstack(parts)
  print(t,crs.name,n,bbox.bounds,pts.shape,sha(path),flush=True)
  np.save(base/(t+'.npy'),pts)
def dates(g):
 def utc(sec):return (datetime.datetime(1980,1,6)+datetime.timedelta(seconds=float(sec)+1e9-18)).date().isoformat()
 return '/'.join(dict.fromkeys([utc(min(g)),utc(max(g))])) if len(g) else ''
if __name__=='__main__' and sys.argv[1]=='--extract':
 for t in sys.argv[2:] or tiles:extract(t)
 sys.exit()
def writer(f,fields,rows):
 with f.open('w',newline='') as out:
  w=csv.writer(out);w.writerow(fields.split());w.writerows(rows)
def footprint(k):
 folder=base.parent/str(k)/'measurements';folder.mkdir(parents=True,exist_ok=True)
 r=rings[k][0]
 assert np.array_equal(r[0],r[-1])
 anchors=np.unravel_index(np.linalg.norm(r[:,None]-r,axis=2).argmax(),(len(r),len(r)))
 rows=[]
 for j,(e,n) in enumerate(r):
  x,z=np.round([e-155235,187849-n],6)
  assert np.hypot(x+155235-e,187849-z-n)<1e-6
  rows.append([0,j,round(e,6),round(n,6),{anchors[0]:'D1',anchors[1]:'D2'}.get(j,''),x,-z,x,z])
 writer(folder/'footprint.csv','ring vertex E N anchor Blender_X Blender_Y glTF_X glTF_Z',rows)
 return folder,anchors
if __name__=='__main__' and sys.argv[1]=='--footprints':
 for k in ids:print(k,footprint(k))
 sys.exit()
from scipy.ndimage import label,binary_closing,gaussian_filter1d
from scipy.signal import find_peaks
from scipy.stats import binned_statistic_2d
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib import patheffects as pe
def r3(x):return round(float(x),3)
def stats(x):return list(map(r3,np.percentile(x,[50,10,90]))) if len(x) else ['','','']
def collect(k):
 p=polys[k];sh.prepare(p)
 region=p.buffer(12);a,b,c,d=region.bounds
 clouds=[];bounds=[];scans=[];images=[];imboxes=[]
 grid={f['attributes']['Tile_Name_']:Polygon(f['geometry']['rings'][0]) for f in json.loads((base/'grid.json').read_text())['features']}
 for t,s in tiles.items():
  gridpoly=grid[t+'_'+s]
  if not region.intersects(sh.affinity.scale(gridpoly,xfact=US,yfact=US,origin=(0,0))):continue
  with laspy.open(tilepath(t)/(t+'.laz')) as f:
   h=f.header;rect=box(*(h.mins[:2]*US),*(h.maxs[:2]*US));bounds.append(rect)
  pts=np.load(base/(t+'.npy'),mmap_mode='r');x,y=pts[:,:2].T
  pts=pts[(x>=a)&(x<=c)&(y>=b)&(y<=d)]
  clouds.append(pts)
  x,y,z,g,tim=pts.T
  foot=sh.contains_xy(p,x,y);apr=sh.contains_xy(p.buffer(8),x,y)&~foot
  img=tilepath(t)/(t+'_'+s+'.tif')
  with rio.open(img) as f:
   assert f.crs.to_epsg()==6527 and abs(f.transform.a-.5)<1e-6 and abs(f.transform.e+.5)<1e-6
   delta=gridpoly.hausdorff_distance(box(*f.bounds))*US;assert delta<.001
   imboxes.append(box(*(np.array(f.bounds)*US)))
   w=rio.windows.from_bounds(a/US,b/US,c/US,d/US,f.transform)
   w=rio.windows.Window(np.floor(w.col_off),np.floor(w.row_off),np.ceil(w.width)+1,np.ceil(w.height)+1).intersection(rio.windows.Window(0,0,f.width,f.height))
   mask=f.dataset_mask(window=w)>0
   im=f.read([1,2,3],window=w).transpose(1,2,0)
   L,B,R,U=np.array(f.window_bounds(w))*US;images.append((im,[L,R,B,U]))
   ix=L+(np.arange(mask.shape[1])+.5)*US/2;iy=U-(np.arange(mask.shape[0])+.5)*US/2
   zz=sh.contains_xy(p,ix[None,:],iy[:,None]);oo=sh.contains_xy(p.buffer(8),ix[None,:],iy[:,None])&~zz
   sc=[t,dates(tim[foot|apr]),r3(rect.intersection(p).area),int(sum(foot&(g==6))),int(sum(foot&(g==2))),int(sum(apr&(g==2))),int(sum(apr&(g==6))),img.name,zz.sum(),(mask&zz).sum(),oo.sum(),(mask&oo).sum(),np.sum((zz|oo)&(im.max(axis=2)==0)),round(delta,6)]
   scans.append(sc)
 return np.vstack(clouds),sh.union_all(bounds),sh.union_all(imboxes),scans,images
def build(k):
 folder,anchors=footprint(k);p=polys[k];r=rings[k][0];pts,bounds,ibounds,scans,images=collect(k)
 writer(folder/'coverage.csv','tile UTC footprint_m2 inside_class6 inside_class2 approach_class2 approach_class6 image pixels_in valid_in pixels_approach valid_approach black_RGB_both grid_delta_m',scans)
 x,y,z,cl,tim=pts.T
 a,b,c,d=p.buffer(10).bounds;a,b,c,d=int(a),int(b),int(c)+1,int(d)+1
 def cells(g,h):
  m=cl==g
  he=binned_statistic_2d(y[m],x[m],z[m],'median',bins=(np.arange(b,d+h,h),np.arange(a,c+h,h)))[0]
  count=binned_statistic_2d(y[m],x[m],z[m],'count',bins=(np.arange(b,d+h,h),np.arange(a,c+h,h)))[0]
  u,v=np.meshgrid(np.arange(a,c,h)+h/2,np.arange(b,d,h)+h/2)
  return u,v,he,count
 e,n,H,q=cells(6,.5);ue,un,G,gq=cells(2,1)
 clip=p.buffer(1.5)
 ok=sh.contains_xy(clip,e,n)&np.isfinite(H)
 others=[o.buffer(3) for i,o in polys.items() if i!=k and o.distance(p)<15]
 band=p.buffer(8).difference(p.buffer(3)).difference(sh.union_all(others))
 bg=sh.contains_xy(band,ue,un)
 ring=bg&np.isfinite(G);ground,gl,gh=stats(G[ring])
 levels=[];labelmap=np.full(H.shape,'',dtype='U8')
 source='+'.join(i[0] for i in scans)
 def rec(code,kind,xx,yy,hh,qq,sel,conf):
  zmid,lo,hi=stats(hh[sel])
  pos=[r3(f(i[sel])) for f in [min,max] for i in [xx,yy]]
  j=np.argmin((xx[sel]-xx[sel].mean())**2+(yy[sel]-yy[sel].mean())**2)
  ex,ny=xx[sel][j],yy[sel][j]
  coeff=np.linalg.lstsq(np.c_[xx[sel]-ex,yy[sel]-ny,np.ones(sel.sum())],hh[sel],rcond=None)[0]
  levels.append([code,kind,ex,ny,zmid,ground,r3(zmid-ground),sel.sum(),int(qq[sel].sum()),lo,hi,*pos,dates(tim),source,conf,*map(r3,coeff[:2])])
 rec('G','background',ue,un,G,gq,ring,'high')
 # Neighbor-connected, non-overlapping bands ordered by support.
 edges=np.arange(ground+1,100,.05)
 hist=gaussian_filter1d(np.histogram(H[ok],edges)[0].astype(float),2.4)
 peaks=find_peaks(hist,distance=10,prominence=1.2)[0]
 groups=[];available=ok.copy()
 for pk in sorted(peaks,key=lambda i:-hist[i]):
  mid=edges[pk]+.025
  mask=available&(np.abs(H-mid)<=.35)
  region,mx=label(binary_closing(mask,iterations=2),np.ones((3,3)))
  for j in range(1,mx+1):
   sel=(region==j)&mask
   if sel.sum()<28:continue
   groups.append(sel);available&=~sel
 groups.sort(key=lambda s:-s.sum())
 for i,sel in enumerate(groups,1):
  code='R%02d'%i;labelmap[sel]=code
  rec(code,'upper patch',e,n,H,q,sel,'high' if sel.sum()>=200 and np.ptp(np.percentile(H[sel],[10,90]))<.3 else 'medium')
 writer(folder/'levels.csv','id kind example_E example_N H_NAVD88 background_G rise_G cells returns p10 p90 min_E min_N max_E max_N UTC tiles confidence dH_dE dH_dN',levels)
 writer(folder/'surface_cells.csv','E N H_NAVD88 class count patch',([u,v,r3(h),g,int(o),code] for g,uu,vv,hh,qq,ll in [(6,e,n,H,q,labelmap),(2,ue,un,G,gq,np.where(ring,'G',''))] for u,v,h,o,code in zip(*[m[np.isfinite(hh)] for m in [uu,vv,hh,qq,ll]])))
 # Sample exterior strips along source segments, preserving gaps.
 outside=~sh.contains_xy(sh.union_all([p]+[polys[ii] for ii in polys if ii!=k and polys[ii].distance(p)<10]),ue,un)
 rows=[]
 for i,(pt,end) in enumerate(zip(r[:-1],r[1:])):
  vec=end-pt;L=np.linalg.norm(vec);dr=vec/L
  norm=np.array([-dr[1],dr[0]])*(-1 if Polygon(r).exterior.is_ccw else 1)
  for j in range(int(np.ceil(L/3))):
   dist=L*(j+.5)/np.ceil(L/3);ctr=pt+dr*dist
   off=(ue-ctr[0])*norm[0]+(un-ctr[1])*norm[1];along=(ue-ctr[0])*dr[0]+(un-ctr[1])*dr[1]
   sel=(np.abs(along)<1.5)&np.isfinite(G)&outside
   near=sel&(off>0)&(off<=2)
   far=sel&(off>2)&(off<=5)
   rows.append([i,i+1,r3(dist),*map(r3,ctr),*map(r3,norm),near.sum(),*stats(G[near]),far.sum(),*stats(G[far])])
 writer(folder/'approaches.csv','v1 v2 along_m E N outward_E outward_N near_n near_H near_p10 near_p90 far_n far_H far_p10 far_p90',rows)
 # Compare patches on the same band on either side of nominal tile boundaries.
 seams=[]
 for axis,xy,cut in [('E',e,510000*US),('N',n,615000*US)]:
  if xy.min()>=cut or xy.max()<=cut:continue
  for i,sel in enumerate(groups,1):
   left=sel&(xy>=cut-3)&(xy<cut);right=sel&(xy>=cut)&(xy<cut+3)
   if (left|right).any():seams.append([axis,r3(cut),'R%02d'%i,left.sum(),*stats(H[left]),right.sum(),*stats(H[right])])
 writer(folder/'seams.csv','axis cut patch negative_n negative_H negative_p10 negative_p90 positive_n positive_H positive_p10 positive_p90',seams)
 # Local ortho and class-separated plans. Keep north up.
 fig,axes=plt.subplots(1,3,figsize=(18,7.8))
 for im,extent in images:axes[0].imshow(im.astype(float)/np.iinfo(im.dtype).max,extent=extent,origin='upper')
 for ax,title in zip(axes,['NJ 2025  /  original GIS vertices','USGS  /  class 6 · 0.5 m','USGS  /  class 2 · 1 m']):
  ax.set_title(title,fontsize=11)
  ax.set_xlim(a,c);ax.set_ylim(b,d);ax.set_aspect('equal');ax.set_facecolor('#e5ebef')
  ax.xaxis.set_major_formatter(FuncFormatter(lambda x,i:'%d'%(x-155000)))
  ax.yaxis.set_major_formatter(FuncFormatter(lambda x,i:'%d'%(x-187000)))
  ax.tick_params(labelsize=8)
  ax.plot(*r.T,color='#fff48b' if ax==axes[0] else '#172332',lw=1.2)
  for j,o in polys.items():
   if j==k or not box(a,b,c,d).intersects(o):continue
   cut=o.intersection(box(a,b,c,d))
   for part in sh.get_parts(o):ax.plot(*part.exterior.xy,color='#de4564',lw=.9)
   if cut.area>4:ax.text(*cut.representative_point().coords[0],str(int(j)),fontsize=7,ha='center',color='white',bbox=dict(fc='#b82c49',lw=0,pad=1))
  ax.set_xlabel('E − 155000 m');ax.set_ylabel('N − 187000 m')
  ax.annotate('N',xy=(.06,.98),xytext=(.06,.89),xycoords='axes fraction',arrowprops=dict(arrowstyle='-|>',color='#052034'),ha='center',fontsize=9,bbox=dict(fc='white',lw=0,pad=1))
 def txt(ax,xx,yy,s,clr='white',size=8):
  ax.text(xx,yy,s,fontsize=size,color=clr,ha='center',va='center',path_effects=[pe.withStroke(linewidth=2,foreground='#122136')])
 seen=[]
 for i in list(anchors)+list(range(len(r)-1)):
  if any(np.linalg.norm(r[i]-xy)<(d-b)*.032 for xy in seen):continue
  seen.append(r[i]);txt(axes[0],*r[i],str(i),'#ffff87' if i not in anchors else '#84fff1')
 for ax,arr,inside in [(axes[1],H,ok),(axes[2],G,ring)]:
  lo,hi=np.percentile(arr[inside],[1,99])
  graph=ax.imshow(arr,extent=[a,c,b,d],origin='lower',cmap='viridis',vmin=lo,vmax=hi,interpolation='nearest')
  fig.colorbar(graph,ax=ax,orientation='horizontal',pad=.1,shrink=.7,aspect=38,label='NAVD88 m · clipped to P01–P99')
 seen=[]
 for row in levels[1:]:
  xy=np.array(row[2:4])
  if any(np.linalg.norm(xy-u)<(d-b)*.054 for u in seen):continue
  seen.append(xy);txt(axes[1],*xy,row[0])
 fig.suptitle(f'Livingston  /  {k}      ·      EPSG:6526    /    north up      ·      Rutgers GIS Services   +   NJOGIS   +   USGS 3DEP',fontsize=13)
 fig.tight_layout();fig.savefig(folder/'plan.png',dpi=140,bbox_inches='tight');plt.close(fig)
 md=summary(k,r,anchors,p,scans,bounds,ibounds,levels,bg,ring,ok,H,e,n,labelmap,seams)
 (folder/'MEASUREMENTS.md').write_text(md)
 print(k,ground,[(i[0],i[4],i[7]) for i in levels],flush=True)
def summary(k,r,anchors,p,scans,bounds,ibounds,levels,bg,ring,ok,H,e,n,labelmap,seams):
 apr=p.buffer(8).difference(p)
 grid=sh.contains_xy(p,e,n)
 info=f"""# {k} · GIS and surface controls

Measured · 16 December 2026 · survey agent · local research only

[Interpretation](READING.md) · [Plan](plan.png) · [Original vertices](footprint.csv) · [Levels](levels.csv) · [Sample grid](surface_cells.csv) · [Approaches](approaches.csv) · [Outside candidates](projections.csv) · [Tile coverage](coverage.csv) · [Seams](seams.csv) · [Methods, rights and inputs](../../_shared/METHODS.md)

## Horizontal controls

Rutgers GIS LIV, ring 0. Area **{p.area:.3f} m²**, {len(r)} vertices with closure. Bounds (min E, min N, max E, max N) {tuple(map(r3,p.bounds))} m in EPSG:6526. Original index order. Diameter anchors use **H = 35 m as a horizontal reference only**, independent of actual grade. glTF Y = H − 35. Both inverse horizontal checks under 0.000001 m, all four grids available, 4178 Hausdorff {err:.6f} m. High confidence in conversion, unknown survey accuracy.

| Anchor | Vertex | E | N | glTF X | Y | Z |
|---|---:|---:|---:|---:|---:|---:|
"""
 for i,j in enumerate(anchors,1):
  u,v=r[j];info+=f'| D{i} | {j} | {u:.6f} | {v:.6f} | {u-155235:.6f} | 0 | {187849-v:.6f} |\n'
 info+=f"""
## Coverage

USGS {levels[0][16]} acquired {levels[0][15]} UTC. Header union covers {100*p.intersection(bounds).area/p.area:.5f}% inside and {100*apr.intersection(bounds).area/apr.area:.5f}% of the outer 8 m. NJ 2025 image extents cover {100*p.intersection(ibounds).area/p.area:.5f}% and {100*apr.intersection(ibounds).area/apr.area:.5f}% respectively. Valid image pixels inside {sum(i[9] for i in scans)}/{sum(i[8] for i in scans)}, outside {sum(i[11] for i in scans)}/{sum(i[10] for i in scans)}. RGB-zero count across both {sum(i[12] for i in scans)}. See coverage.csv for per-tile evidence.

Inside the polygon, {sum(i[3] for i in scans):,} non-withheld class 6 returns ({sum(i[3] for i in scans)/p.area:.2f}/m²) populate {(grid&np.isfinite(H)).sum():,}/{grid.sum():,} half-metre cell centers. {sum(i[4] for i in scans):,} class 2 returns fall inside. In the outer 8 m, {sum(i[5] for i in scans):,} class 2 returns ({sum(i[5] for i in scans)/apr.area:.2f}/m²). Background grade uses {ring.sum():,}/{bg.sum():,} eligible metre cells. A crossing of the mapped outline by low or high returns alone cannot establish an open path or a solid facade.

## Surface measurements

Medians and P10–90 in absolute NAVD88 metres. Rise is relative to G only. Example point is an actual cell center near the patch centroid. The recorded sample spread describes variation, not vertical accuracy. R codes designate connected class 6 bands, potentially roof fabric, projections or plant. Confidence describes the sampled H only. No assignment of use or wall line by height.

| ID | E, N | H | P10–90 | Rise | Cells | Confidence |
|---|---|---:|---:|---:|---:|---|
"""
 for row in levels:info+=f'| {row[0]} | {row[2]}, {row[3]} | {row[4]} | {row[9]}–{row[10]} | {row[6]} | {row[7]} | {row[17]} |\n'
 info+=f"""
Of {ok.sum():,} observed class 6 cells inside or within 1.5 m, {(ok&(labelmap=="")).sum():,} remain outside the retained bands. Check the gridded surface before filling gaps, flattening a slope or modeling a small projection. Outer samples may include neighbors. The plan suppresses colliding labels. Use the CSV for all patches and vertices. {len(seams)} patch/axis comparisons within 3 m of a nominal tile boundary are in seams.csv.

**Unknown.** Sill heights, stairs, ramps, grade under overhead volumes, facade openings, parapet and equipment limits. No verified door station was supplied to this calculation. Look up the nearest segment station in approaches.csv, then check the exact footprint of the landing against surface_cells.csv and a side photograph before fixing any threshold. Empty values mean no qualifying sample.

## Reproduce

From RUlive, run `phase-2/build/env/bin/python research/livingston/_shared/survey.py {k}` after [input preparation](../../_shared/METHODS.md). Source coordinates are never corrected to an orthophoto edge.
"""
 return info
if __name__=='__main__':
 for k in map(int,sys.argv[1:]):build(k)
