"""Independent round-trip checks and the detached shade section. No site export."""
from contact import *
from PIL import ImageFont
from collections import defaultdict
def doc(path):
 data=Path(path).read_bytes()
 return json.loads(data[20:20+int.from_bytes(data[12:16],'little')])
a,b=[doc(f) for f in ['../round-3/model.glb','model.glb']]
print('meshes',len(b['meshes']),'primitives',sum(len(m['primitives']) for m in b['meshes']))
for key in ['RetailPane','DoorPane','TowerPane','BridgePane','Hands','Dial']:
 prior,after=[next(m for m in f['materials'] if m['name']=='RUL_A_'+key) for f in [a,b]]
 assert prior==after
 print('unchanged',key,prior.get('alphaMode','OPAQUE'))
def bygroup(path):
 return {(n,m):t for n,m,t in load(path,lambda n:True)}
old=bygroup('../round-3/model.glb')
new=bygroup('model.glb')
for part in ['Timepiece','Clock','Entry','Core','RoofPlant','Lantern','SouthBridge','NorthBridge','Transitions','Thresholds','Supports']:
 name='RUL_A_'+part
 items={key for key in old if key[0]==name}
 assert items and items=={key for key in new if key[0]==name}
 assert all(np.array_equal(old[key],new[key]) for key in items)
 print(part,'unchanged',sum(len(old[key]) for key in items))
def readrows(p):return list(csv.DictReader(open(p)))
q=readrows('approaches.csv')
for row in readrows('../round-3/approaches.csv'):
 assert row in q,row
print('All prior 7 approach records exact. Additional',next(i for i in q if i['bay']=='N07'))
for name in ['baseline-overlaps','overlaps']:
 check=json.load(open(name+'.json'))['broad_overlaps']
 print(name,len(check),'broad groups','total',round(sum(v['overlap_m2'] for v in check),4))
 print('retail intersections',[(v['plane_m'],k,u) for v in check for k,u in v['largest_pairs_m2'].items() if 'Retail' in k and u>.08])
# Validate all column axes against the actual skirt and site under the 24-gons.
with open('posts.csv','w') as f:
 w=csv.writer(f);w.writerow('U V E N host min_H max_H shoe_bottom cap_top'.split())
 for line in open('validation.txt'):
  if not line.startswith('post '):continue
  x,y,h=map(float,line.split()[1:])
  p=sh.Point(x,y).buffer(.319,quad_segs=6)
  ext=list(extrema(p));lo,hi=min(ext)[0],max(ext)[0]
  ts=np.concatenate([t for (n,m),t in new.items() if 'Retail_' in n and m.endswith('Silver')]).reshape(-1,3)
  heights=ts[abs(np.linalg.norm(ts[:,:2]-[x,y],axis=1)-.319)<.001,2]
  assert len(heights) and min(heights)<lo
  w.writerow([x,y,*np.round(np.array([x,y])@R+O,4),grade(x,y)[1],round(lo,4),round(hi,4),round(min(heights),4),round(max(heights),4)])
print('Shoes checked',len(readrows('posts.csv')))
# Sample actual cell centres once. Screen envelopes and boxes have different tops.
r,step,nodata=raster('building_navd88_m')
i,j=np.indices(r.shape)
xy=(np.stack([155070+(j+.5)*step,187972-(i+.5)*step],-1)-O)@R.T
with open('screens.csv','w') as f:
 w=csv.writer(f);w.writerow('run x y X Y base frame_top cells above_1m P10 P50 P90 P99'.split())
 for n,x,y,X,Y,h in [('SW',-127,-128,-116,-112,L),('NE',-126,-45,-117.5,-29.75,H),('elbow',-117,-1.4,-98,7,H)]:
  q=r[sh.contains_xy(box(x,y,X,Y),*xy.transpose(2,0,1))&(r!=nodata)&np.isfinite(r)]
  row=[n,x,y,X,Y,h,h+2,len(q),sum(q>h+1),*np.percentile(q,[10,50,90,99]).round(3)]
  print('roof',row);w.writerow(row)
# Plan station estimates bracket the displaced shade roof, not the footing locations.
img=Image.new('RGB',(1530,886),'#faf9f4');d=ImageDraw.Draw(img)
def txt(x,y,t,size=20,bold=False,col='#153449'):
 d.text((x,y),t,font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',size),fill=col)
txt(54,33,'4177     /     Plaza stair beside the detached shade',34,True)
txt(55,90,'0991, 0992, 0994    •    not the clock apron    /    survey before any paving change    /    NAVD88 metres')
txt(55,148,'Current host     ·     across the stair, toward the lawn',23,True)
txt(55,188,'SW',18);txt(909,188,'NE',18)
def pt(v,h):return 99+(v+144)*57,504-(h-35)*228
for h in [35,35.25,35.50,35.75,36]:
 d.line([pt(-144,h),pt(-130,h)],'#dadacf',2)
 txt(34,pt(-144,h)[1]-10,f'{h:.2f}',17)
for v in range(-144,-129,2):txt(pt(v,35)[0]-15,520,str(v),17)
txt(311,554,'V along the storefront axis (m)',18)
with open('shade-site.csv','w') as f:
 w=csv.writer(f);w.writerow('U V E N H host'.split())
 for k,(u,col) in enumerate([(-101,'#3667ab'),(-97,'#147d70'),(-93,'#b4503b')]):
  ps=[]
  for v in np.arange(-144,-129.99,.125):
   h,n=grade(u,v);ps.append(pt(v,h))
   w.writerow([u,v,*np.round(np.array([u,v])@R+O,4),round(h,4),n])
  d.line(ps,col,4)
  txt(971,256+47*k,f'U {u} m     /     {grade(u,-136)[0]-grade(u,-132)[0]:.3f} m fall',21,True,col)
txt(970,204,'V −136 to −132',20,True)
txt(970,431,'Host is continuous at these cuts.',20)
txt(970,470,'No exposed stair mesh inferred.',20)
txt(55,616,'Photo interpretation     /     relative only',23,True)
d.line([(70,698),(185,698),(185,734),(270,734),(270,770),(355,770),(355,806),(440,806),(440,842),(619,842)],'#284758',5)
d.line([(117,697),(117,658),(155,658),(487,781),(539,781),(539,842)],'#b4503b',4)
txt(666,665,'0992 shows three intermediate surfaces near the rail.',21)
txt(666,704,'Four changes of level are plausible at this end. Check the taper.',21)
txt(666,743,'Test 0.13–0.17 m rise and 0.30–0.44 m going only as ranges.',21)
txt(666,782,'Locate both rail ends, planting curb and posts independently.',21)
txt(666,821,'Henry’s separate S06 seat stays at H35.0967.',21,True)
img.save('previews/Plaza.png')
for key in old:
 if key[0] in ('RUL_A_NorthBase','RUL_A_Return','RUL_A_Southwest') and key[1] not in ('RUL_A_Sand','RUL_A_Metal'):
  assert np.array_equal(old[key],new[key]),key
print('Upper wings and NE ground unchanged apart from sill and frame cleanup')
