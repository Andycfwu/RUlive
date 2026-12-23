"""Reproduce archived C stations and measure R8 support holes. Read-only inputs."""
from network import *
from inspect_mesh import read
import generate as G
from PIL import Image,ImageDraw,ImageFont
def examine():
 G.inputs();rows=[];gaps=[];report=[]
 meta=data(OUT/'provenance.json')['buildings'];assets=data(OUT/'assets.json')
 prior=data(G.R/'out/assets.json')
 pin(T/'building-3/modeling/round-8/work/B3-02/HANDOFF.md')
 R8=sample.r8()
 scores={(r['id'],r['metric']):r for r in table(P/'scores.csv')}
 outside=['4158','3861','3056','6278','8321']
 for a in assets:
  i=a['id'].split(':')[1];l=a['lod']
  if i not in ['4177','4178','4179','4145','4152','4147','8433','8794','8439',*G.anchors,*outside]:continue
  t,up,down,cap,bed,base=model(a,meta[i])
  if i=='4179':
   O,B=frame(i)
   for j,x in enumerate([(155434.70362337,187758.04980305),(155427.87812397,187763.08199521),(155400.98949528,187816.69928017),(155396.55665620,187810.68672351)]):
    pts=[x+a*B[int(j<2)] for a in [-.01,.01]]
    hits=[sample.sample(*p) for p in pts]
    drop=round((hits[0]['H']-hits[1]['H'])*1000,3)
    assert drop==[195.605,108.534,41.945,40.264][j]
    z=TIN(down).z(pts)
    rows.append(dict(id=i,control='B3-02-00'+str(j+1),lod=l,E=x[0],N=x[1],drop_mm=drop,minus=hits[0]['hits'],plus=hits[1]['hits'],solid_distance_m=sh.LineString(pts).distance(base),soffit_H=[v if np.isfinite(v) else None for v in z]))
  if i in ['4145','4177','4178','4179']:
   for edge in boundary(bed):
    line=sh.LineString(edge);idx=R8.tree.query(line,predicate='intersects')
    for gap in sh.get_parts(line-sh.union_all(R8.tree.geometries[idx])):
     if gap.length>.00001:gaps.append(dict(id=i,lod=l,length=gap.length,E=gap.centroid.x,N=gap.centroid.y,start=list(gap.coords[0]),end=list(gap.coords[-1])))
  old=next((r for r in prior if r['id']==a['id'] and r['lod']==l),None)
  bb=G.polys[i]
  x,y=centers[a['campus']];gap=bb.distance(sh.box(x-150,y-150,x+150,y+150))
  if i in outside:assert gap>0
  prev=None
  if old:
   b=fetch(G.R/'out'/old['path']);assert sha(b)==old['sha256'];prev=read(b)
  sc=scores.get((i,'actual_roof_all_'+str(l)),{})
  report.append(dict(id=i,name=G.catalog[i]['name'],campus=a['campus'],lod=l,outside_m=round(gap,2),cells=' '.join(a['cells']),R9_bytes=old and old['bytes'],bytes=a['bytes'],R9_triangles=len(prev) if old else None,triangles=len(t),R9_top=round(prev[:,:,2].max(),3) if old else None,top=round(up[:,:,2].max(),3),R9_base=round(prev[:,:,2].min(),3) if old else None,base=round(bed[:,:,2].min(),3),roof_bins=sc.get('n'),median_abs=sc.get('median_abs'),p95=sc.get('p95')))
 for file,arr in [('returns',rows),('uncovered',gaps),('compare',report)]:save(P/(file+'.csv'),csvbytes(arr))
 print(rows[:2]);print(len(gaps),'uncovered segments')
 # Produce current north-up class plots and compare tiny outlines with older NJ imagery.
 ids=['4152','4158','3893','8433','5024','6351','3688','3910','8314','3085','8794','8439']
 plots=Image.new('RGB',(4*328,3*356),'#f3f5f7');ev=Image.new('RGB',(800,448),'white')
 font=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',17)
 for n,i in enumerate(ids):
  p=G.polys[i];c=G.catalog[i]['campus'];center=np.array(p.centroid.coords[0]);a,b,d,e=p.bounds
  u,r,low=returns(G.refs[i],p)
  scale=143/max(center[0]-a,d-center[0],center[1]-b,e-center[1])
  def xy(q):return tuple((q-center)*[scale,-scale]+[164,183])
  img=Image.new('RGB',(326,354),'white');draw=ImageDraw.Draw(img)
  draw.text((12,8),f'{i}     roof {len(u)}     ground {sh.contains_xy(p,*low[:,:2].T).sum()}',fill='#112944',font=font)
  for pts,color in [(u,'#4381b6'),(low,'#d7462b')]:
   for q in pts[:,:2]:draw.circle(xy(q),min(6,max(1.3,.48*scale)),fill=color)
  for poly in sh.get_parts(p):draw.line([xy(q) for q in poly.exterior.coords],fill='#26313b',width=2)
  plots.paste(img,(n%4*328,n//4*356))
  if i in ('5024','6351'):
   path=WAY/'input'/f'{c}.ortho.jpg';jpeg=fetch(path);assert sha(jpeg)==data(Path(str(path)+'.meta'))['sha256']
   ctr=np.rint(750+(center-centers[c])*[5,-5]).astype(int)
   assert all((ctr>=50)&(ctr<=1450))
   tile=Image.open(io.BytesIO(jpeg)).crop((*list(ctr-50),*list(ctr+50))).resize((398,398))
   draw=ImageDraw.Draw(tile);draw.line([tuple((np.asarray(q)-centers[c])*[19.9,-19.9]+(750-ctr+50)*3.98) for q in p.exterior.coords],fill='#ffba42',width=2)
   x=0 if i=='5024' else 400;ev.paste(tile,(x,0));ImageDraw.Draw(ev).text((x+8,410),i+'   REG / NJOGIS 2020   •   20 m',fill='#142b3b',font=font)
 for file,img,fmt in [('returns.png',plots,'PNG'),('evidence.jpg',ev,'JPEG')]:
  buf=io.BytesIO();img.save(buf,format=fmt,quality=94);save(P/file,buf.getvalue())
 xy=(155410.5,187549.5)
 dump(P/'sources.json',dict(inputs=pins,lynton=dict(EN=xy,release=sample.sample(*xy),class2=float(obs('621_750')[0][0,200,160]))))
if __name__=='__main__':examine()
