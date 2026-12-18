from core import *
from surface_read import load,c,s
from scipy.spatial import cKDTree
def check(n):
 return surface(n) or n.startswith(('RUL_BECK_LandingNE','RUL_CARR_F006_Flags','Site7 / patio Terrace','Terrain /','Paths /','Streets /','Commons /')) and not ('Datum' in n or n.endswith(('Planting','Furnishings','Lights','Shelter')))
ground=[];tops=[]
for n,m,t in load('assets/Livingston.glb',check):
 t[:,:,:2]=t[:,:,:2]@np.array([[c,-s],[s,c]])+[300,845]
 (tops if n.endswith('Masonry') else ground).append((n,t))
g=Ground(ground);m=Ground(tops)
def rows(f):return list(csv.DictReader(open(f)))
out=[]
def probe(group,name,q,ref):
 h,n=g.hit(q)
 if group=='tier':
  H,N=m.hit(q)
  if H>h:h,n=H,N
 out.append([group,name,*np.round(q+[155000,187000],5),ref,round(h,6),round((h-ref)*1000,3),n])
for f,group in [('../master-round-7/assets/contacts.csv','prior'),('assets/placements.csv','placement')]:
 for r in rows(f):
  q=np.array([float(r['E'])-155000,float(r['N'])-187000])
  probe(group,r['point'] if group=='prior' else r['item'],q,float(r['tested_H'] if group=='prior' else r['base_H']))
for i,(r,H,L,R) in enumerate([(13.63,36.505,-85,53),(14.12,36.17,-83,53),(14.58,35.835,-80,51),(15.0,35.50,-65,32)]):
 for a in np.linspace(L,R,26):probe('tier',str(i+1),C+unit(a)*r,H)
with open('assets/checks.csv','w') as f:
 w=csv.writer(f);w.writerow(['group','point','E','N','reference_H','export_H','difference_mm','mesh']);w.writerows(out)
for group in ['prior','placement','tier']:
 v=[q for q in out if q[0]==group];print(group,len(v),'max delta mm',max(abs(q[-2]) for q in v));print([q for q in v if abs(q[-2])>1][:3])
cloud=np.load('build/cloud.npy')
r=np.linalg.norm(cloud[:,:2]-C,axis=1);a=np.degrees(np.arctan2(*(cloud[:,:2]-C).T[::-1]))
stats={}
for title,filt in [('coping',(r>13.25)&(r<13.79)),('walk',(r>15.65)&(r<17.7)),('back',(r>9.5)&(r<12.5))]:
 p=cloud[filt&(a>-82)&(a<51)&(cloud[:,2]<38)&(cloud[:,2]>34.4)]
 errs=[]
 for x,y,z,*_ in p:
  h=max(g.hit([x,y])[0],m.hit([x,y])[0]);errs.append(h-z)
 stats[title]={'count':len(p),'median_error_m':np.median(errs),'median_absolute_m':np.median(np.abs(errs)),'p90_absolute_m':np.percentile(np.abs(errs),90)}
print(stats);Path('assets/cloud-check.json').write_text(json.dumps(stats,indent=2))
assert max(abs(q[-2]) for q in out)<1
