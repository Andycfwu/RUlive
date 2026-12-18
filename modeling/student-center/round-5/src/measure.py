"""Local checks on non-withheld survey returns and the independent campus path layer."""
from controls import *
import pyproj
from PIL import Image,ImageDraw,ImageFont
u,v,h,k=np.load('.work/H8D8.npy').T
out=[]
def sample(key,c,a,b,d,e,l,t):
 m=(u>=a)&(u<b)&(v>=d)&(v<e)&(h>=l)&(h<t)&(k==c)
 z=h[m];cell=1 if c==2 else .5
 grid=np.floor(np.c_[u[m],v[m]]/cell)
 _,idx=np.unique(grid,axis=0,return_inverse=True)
 idx=idx.reshape(-1)
 cellH=[np.median(z[idx==j]) for j in np.unique(idx)]
 out.append([key,c,round(a,4),round(b,4),round(d,4),round(e,4),l,t,len(z),cell,len(cellH),*([round(x,4) for x in (*np.percentile(z,[10,50,90]),np.median(cellH),u[m].min(),u[m].max())] if len(z) else ['']*6)])
sample('H03 deck band',6,-4,-1,29,36,39.75,40)
sample('H03 rim band',6,-4,-1,29,36,40,40.4)
sample('H03 outer roof',6,-2,0,22,42.3,44.22,44.65)
sample('H03 high screen',6,0,14,30,38,47,48)
sample('H03 patio',2,-5.45,-3.3,30.6,37.4,34.5,35)
sample('H03 possible wall',1,-6,-4,29,38,35.42,35.60)
sample('H02 joint',6,0,3.3,14,16,43,43.6)
for i,y in enumerate([49.05,63.83,78.54],1):
 sample('H04 cap '+str(i),6,21,23.2,y-2.5,y+2.5,39.5,39.95)
 sample('H04 high '+str(i),6,23,24,y-2,y+2,42.4,42.7)
for i,(x,y) in enumerate([(69.85,48.42),(68.05,62.64),(66.31,78.12)],1):
 sample('H05 high '+str(i),6,x-1,x+1,y-2,y+2,42.7,43.25)
 sample('H05 cap '+str(i),6,x-.35,x+1.3,y-2.5,y+2.5,39.5,40)
sample('H05 lower return',6,67.5,71,80,84,38.65,39.2)
def table(name,fields,rows):
 with open(name+'.csv','w',newline='') as stream:
  wr=csv.writer(stream);wr.writerow(fields.split());wr.writerows(rows)
table('bands','feature class minU maxU minV maxV minH maxH n grid_m cells p10 median p90 median_of_cells firstU lastU',out)
rows=[]
for key,a,b in [('H01',45,52),('H02',52,63),('H03',63,64),('H04',64,82),('H05',3,19)]:
 for i in range(a,b):
  xy=uv[i:i+2]
  rows.append([key,i,i+1,*np.round(np.r_[xy.flatten(),(xy@R+O).flatten(),edge(i).w],6)])
table('edges','view start end U0 V0 U1 V1 E0 N0 E1 N1 length',rows)
t=pyproj.Transformer.from_crs(3857,6526,always_xy=True)
walk=json.load(open('../../../phase-1a/cache/ruwalk.json'))
rows=[]
for f in walk['features']:
 for ring in f['geometry']['rings']:
  en=np.array(t.transform(*np.array(ring).T)).T
  for (a,b),(x,y) in zip((en-O)@R.T,en):
   for key,l,r,lo,hi in [('H01',12,27,3,6),('H02',0,4,13,19),('H04',20,25,46,84)]:
    if l<a<r and lo<b<hi:rows.append([key,*np.round([a,b,x,y],5)])
table('walks','view U V E N',rows)
im=Image.new('RGB',(1560,950),'#f5f3eb');g=ImageDraw.Draw(im)
dark='#193748';blue='#16736e';clay='#a4432d'
def text(x,y,s,size=23,fill=dark):
 g.text((x,y),s,font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',size),fill=fill)
text(54,38,'4160    /    Lawn patio      •      Site study',42)
text(55,103,'Looking down   /   +V northeast up   /   +U southeast right   /   elevations in metres NAVD88',24)
def pt(x,y):return (round(676+75*x),round(828-75*(y-29.5)))
for a in range(-7,2):g.line([pt(a,29.5),pt(a,38.25)],'#dadcd3')
for b in range(30,39):g.line([pt(-7,b),pt(1,b)],'#dadcd3')
q=list(csv.DictReader(open('patio.csv')))
for key in ['lower_patio','low_wall_cap','left_landing','right_landing','lawn_tie']:
 pts=[pt(float(r['U']),float(r['V'])) for r in q if r['feature']==key]
 if key=='low_wall_cap':g.line(pts,clay,10)
 elif key=='lawn_tie':
  for p in pts:g.circle(p,7,clay)
 else:g.polygon(pts,'#d5e8df',blue,width=3)
for y in (35.65,30.98):
 g.line([pt(-.4,y-.47),pt(-.4,y+.47)],clay,14)
 for j in range(4):g.line([pt(-1.95-.34*j,y-.72),pt(-1.95-.34*j,y+.72)],blue,4)
 text(*pt(-1.78,y+.14),'35.260',21)
g.line([pt(-.4,29.5),pt(-.4,38.25)],dark,3)
text(*pt(-5.16,34.22),'Lower patio',23)
text(*pt(-5,33.78),'34.825',23)
for y,s in [(35.65,'Left'),(30.98,'Right')]:text(*pt(-.19,y+.19),s)
g.line([pt(-7,29.5),pt(-5,29.5)],dark,5)
text(150,840,'2 m',20)
text(834,186,'Trial section   /   both axes',31)
text(834,239,'Glass',21);text(1012,239,'Landing',21);text(1345,239,'Patio',21)
g.line([(860,274),(860,345),(1100,345),(1100,368),(1151,368),(1151,391),(1202,391),(1202,414),(1480,414)],blue,5)
text(918,303,'35.260');text(1326,425,'34.825')
for i,s in enumerate(['Three trial drops of 145 mm at 340 mm spacing.','The right stair is an alternative to test.','Check both landings and the return at the wall.','','Rust line    •    possible wall cap at 35.520','Rust dots    •    provisional lawn tie points','Short bars    •    trial door axes and widths','','Hold all site geometry for field confirmation.','See patio.csv for ordered E, N, H and offsets.']):
 text(834,501+36*i,s,23,clay if i in (4,5,6,8) else dark)
im.save('previews/patio.png')
xy=uv@R+O
rows=[]
for i,((u0,v0),(e,n)) in enumerate(zip(uv,xy)):
 X,Z=e-155235,187849-n
 error=np.linalg.norm((np.array([155235+X,187849-Z])-O)@R.T-[u0,v0])
 assert error<1e-8
 rows.append([0,i,'anchor' if i in (3,19,47,48,66,82) else '',*np.round([e,n,u0,v0,X,Z],8),error])
table('footprint','ring index control E N U V gltf_X gltf_Z round_trip_m',rows)
