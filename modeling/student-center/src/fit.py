"""Read terrain triangles from master without running its scripts or exporting any site mesh."""
from entries import *
from pathlib import Path
import csv,json,struct,hashlib
from PIL import Image, ImageDraw, ImageFont
master=Path('../../master')
raw=(master/'assets/RuLive-Master.glb').read_bytes()
n=struct.unpack_from('<I',raw,12)[0]
doc=json.loads(raw[20:20+n])
node=next(t for t in doc['nodes'] if t.get('name')=='Terrain / Student Center')
assert not set(node)&{'matrix','translation','rotation','scale'}
prim,=doc['meshes'][node['mesh']]['primitives']
def data(idx):
 a=doc['accessors'][idx];v=doc['bufferViews'][a['bufferView']]
 size=3 if a['type']=='VEC3' else 1
 dt={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
 assert v.get('byteStride',np.dtype(dt).itemsize*size)==np.dtype(dt).itemsize*size
 return np.frombuffer(raw,dt,count=size*a['count'],offset=28+n+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,size)
pos=data(prim['attributes']['POSITION'])
idx=data(prim['indices']).reshape(-1,3)
print('Terrain / Student Center SHA256 (positions then indices)',hashlib.sha256(pos.tobytes()+idx.tobytes()).hexdigest())
t=pos[idx][:,:,[0,2,1]]*[1,-1,1]+[155235,187849,35]
# Temporary preview input, never a building resource
preview=[pos[idx]]
for obj in doc['nodes']:
 if obj.get('name') in ['Terrain / Unclassified ground','Terrain / Planting and lawns','Terrain / Lot aprons','Paths / Walks and forecourts','Streets / Pavement','Streets / Curbs','Terrain / Cut edge']:
  assert not set(obj)&{'matrix','rotation','scale'}
  for piece in doc['meshes'][obj['mesh']]['primitives']:
   points=data(piece['attributes']['POSITION'])+np.array(obj.get('translation',[0,0,0]))
   tris=points[data(piece['indices']).reshape(-1,3)]
   preview.append(tris[tris[:,:,2].max(axis=1)>85])
np.ascontiguousarray(np.vstack(preview),dtype='<f4').tofile('.work/terrain.bin')
lo=t[:,:,:2].min(1);hi=t[:,:,:2].max(1)
def grade(en):
 tri=t[((lo<=en)&(en<=hi)).all(1)]
 a,b,c=tri.transpose(1,0,2)
 r,s=np.linalg.solve(np.stack([b[:,:2]-a[:,:2],c[:,:2]-a[:,:2]],2),(en-a[:,:2])[:,:,None])[:,:,0].T
 good=(r>=-1e-6)&(s>=-1e-6)&(r+s<=1.000001)
 assert good.any(),en
 return (a[:,2]+r*(b[:,2]-a[:,2])+s*(c[:,2]-a[:,2]))[good].max()
audit=list(csv.DictReader(open(master/'audit/grades.csv')))
for name in ['Street 0','Plaza 0']:
 rows=[r for r in audit if r['id']=='LSC' and r['where']==name]
 assert len(rows)==5
 err=max(abs(grade([float(r['E']),float(r['N'])])-float(r['grade'])) for r in rows)
 print(name,'master checks max difference',err)
 assert err<.00002
u,v,z,k=np.load('.work/H8D8.npy').T
en=np.c_[u,v]@R+O
ground=en[k==2]
x,y=S.xd(en).T
for a,b,c,d in [(-3.55,.85,0,4.5),(-3.55,.85,4.5,5.5),(-3.55,.85,5.5,6.5),(-3.55,.85,6.5,7.5),(-3.55,.85,7.5,8.5),(-6.75,-5,0,4.5),(1.85,3,0,5),(-6.3,.86,0,1),(-6.3,.86,4,4.9),(.88,1.8,2,5.55)]:
 cls=6 if (a,b) in [(-6.3,.86),(.88,1.8)] else 2
 m=z[(x>a)&(x<b)&(y>c)&(y<d)&(k==cls)]
 print('class',cls,'x/d box',a,b,c,d,'n',len(m),'p10/50/90',np.percentile(m,[10,50,90]).round(4) if len(m) else 'no coverage')
def write(path,fields,rows):
 with open(path,'w',newline='') as out:
  w=csv.writer(out);w.writerow(fields.split())
  for row in rows:w.writerow([round(float(a),6) if isinstance(a,(float,np.floating)) else a for a in row])
def row(f,station,x,d,top,goal):
 e=f.en(x,d);h=grade(e)
 a=(e-O)@R.T
 dist=np.linalg.norm(ground-e,axis=1)
 i=dist.argmin()
 return ['Street' if f==S else 'Plaza',station,x,d,*a,*e,top,h,top-h,goal,top-goal,dist[i],z[k==2][i]]
controls=[]
for f in (S,P):
 for part,(a,b) in [('opening',f.opening)]+[('pair'+str(i+1),ab) for i,ab in enumerate(f.pairs)]:
  for label,value in [('left',a),('center',(a+b)/2),('right',b)]:
   controls.append(row(f,part+'_'+label,value,0,f.height,f.height))
 for x0 in [-2,-.5,0,.5,2]:
  controls.append(row(f,'original_probe',x0,0,f.height,grade(f.en(x0,0)) if f is S and x0>outside else f.height))
 for x0 in [f.opening[0]-.02,f.opening[1]+.02]:
  controls.append(row(f,'foundation_at_return',x0,.16,f.height,f.height))
for d in [.18,2,4.94,wall_end]:
 for side,x0 in [('in',inside),('out',outside)]:
  goal=grade(S.en(x0,d)) if side=='out' else S.height+np.interp(d,*zip(*landing))
  controls.append(row(S,'end_wall_'+side,x0,d,S.height,goal))
write('stations.csv','entry station x d U V E N sill_H master_H exposure_m target_H target_exposure_m nearest_class2_m nearest_class2_H',controls)
# CCW perimeter in EN, then internal transverse controls and outer ties.
lines=[]
def point(kind,seq,x0,d,h=None):
 e=S.en(x0,d);g=grade(e)
 if h is None:h=g
 lines.append([kind,seq,x0,d,*e,h,g,h-g])
corners=[(landing_left,0),(inside,0),(inside,landing[1][0]),(inside,canopy_end),(landing_left,canopy_end),(landing_left,landing[1][0]),(landing_left,0)]
for i,(a,b) in enumerate(corners):point('perimeter',i,a,b,S.height+np.interp(b,*zip(*landing)))
for d,dh in landing:
 for i,a in enumerate([landing_left,*S.opening[:1],sum(S.pairs[0])/2,inside]):
  point('row_'+str(d),i,a,d,S.height+dh)
 point('left_tie',d,-8,d)
 point('outside_wall_hold' if d<=wall_end else 'right_tie',d,outside,d)
for i,a in enumerate([-8,landing_left,-3.55,-1.35,inside,outside]):point('front_tie',i,a,10)
write('landing.csv','line order x d E N target_H master_H change_m',lines)
# Projection of observed scan edges, with wall and thresholds drawn in the same coordinate frame
im=Image.new('RGB',(1450,1050),'#f8f6f0');pen=ImageDraw.Draw(im)
ink='#183444'
def txt(p,s,size=22,color=ink,anchor='la'):
 pen.text(p,s,fill=color,anchor=anchor,font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',size))
def px(a,b):return (755+73*a,170+73*b)
txt((48,30),'4160   /   Street entry     •     LiDAR coverage and landing controls',35)
txt((48,87),'Facing the doors    |    x right, d toward street (m)    |    datum at original center    |    EPSG 6526 + NAVD88',21)
for a in range(-8,5):
 pen.line([px(a,-.3),px(a,10)],'#e0dfd8');txt(px(a,-.5),str(a),16,anchor='mm')
for b in range(11):
 pen.line([px(-8,b),px(4,b)],'#dededb');txt(px(-8.3,b),str(b),16,anchor='mm')
for a,b,c,cl in zip(x,y,z,k):
 if -8<a<4 and -.3<b<10 and cl in (2,6):
  color='#c5cbd0' if cl==6 else '#167775' if c>=36.60 else '#ba6031'
  pen.circle(px(a,b),3 if cl==6 else 4,color)
def line(points,color,width):pen.line([px(*p) for p in points],color,width)
line([(inside,0),(inside,wall_end),(outside,wall_end),(outside,0)],ink,5)
line([(canopy_left,.16),(canopy_left,canopy_end),(inside,canopy_end)],'#a6435d',9)
line(corners,'#3b68c9',2)
line([(-8,.16),(S.opening[0],.16),(S.opening[0],0),(S.opening[1],0)],ink,5)
line([(a,0) for a in S.pairs[0]],'#df9023',10)
for i,(a,_) in enumerate([(-1.35,0),(0,0)]):
 pen.circle(px(a,0),7,ink)
pen.rounded_rectangle([px(-6.13,.85),px(.68,2.94)],12,'#f8f6f0')
txt(px(-5.95,1.2),'No class 2 returns at doors',20)
txt(px(-5.95,1.75),'Proposed sill   36.670 m',22)
txt(px(-5.95,2.3),'Keep grade break at wall',20)
for i,(tag,col) in enumerate([('Ground ≥ 36.60','#167775'),('Ground < 36.60','#ba6031'),('Building returns','#c5cbd0'),('Wall / original + new center',ink),('Door pair','#df9023'),('Canopy','#a6435d'),('Landing boundary','#3b68c9')]):
 pen.circle((1090,200+i*45),7,col);txt((1110,200+i*45),tag,19,anchor='lm')
txt((1080,570),'Depth     Target H',20)
for i,(a,b) in enumerate(landing):txt((1080,614+35*i),f'{a:5.2f} m     {S.height+b:.3f}',19)
txt((55,963),'USGS 3DEP H8D8    /    2023    •    Class 2 and 6 observed points only. Outlined grades are provisional.',20)
im.save('previews/landing.png')
