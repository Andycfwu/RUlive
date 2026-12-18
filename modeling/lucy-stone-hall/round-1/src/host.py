"""Intersect serialized ground geometry, in metres. Never fall back to Datum."""
from controls import *
import sys,hashlib
sys.path.insert(0,str(ROOT/'master-round-5/tools'))
from read_mesh import load,c,s
def extract(path,digest):
 assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
 data=[];names=[]
 for name,mat,t in load(path,lambda n:n.startswith(('Terrain /','Streets /','Paths /')) and 'Datum' not in n):
  t[:,:,:2]=t[:,:,:2]@np.array([[c,-s],[s,c]])+[300,845]
  t=t[((t[:,:,:2].max(axis=1)>[405,306])&(t[:,:,:2].min(axis=1)<[595,590])).all(1)]
  t=t[np.abs(np.linalg.det(t[:,:2,:2]-t[:,2:,:2]))>1e-9]
  if len(t):data.extend(t);names+=[name]*len(t)
 t=np.array(data).reshape(-1,3,3)
 tree=sh.STRtree(sh.polygons(t[:,:,:2]))
 def hit(p):
  found=[]
  for i in tree.query(Point(p),predicate='intersects'):
   a,b,d=t[i];k,l=np.linalg.solve(np.array([a[:2]-d[:2],b[:2]-d[:2]]).T,p-d[:2])
   found.append((round(float(d[2]+k*(a[2]-d[2])+l*(b[2]-d[2])),5),names[i]))
  return max(found) if found else ('','')
 return hit
def hosts():
 d=json.loads((ROOT/'master-round-6-fit/assets/assembly.json').read_text())
 assert d['base']=='7d65ac3a8071b264e6275d6ec19f15f9a8d9d8ead3442aae6e1536f659527061'
 assert d['sha256']=='2cb3e523bb97385de0ba1d3b8332e429a48de668cd3bf3fc520604806d91cc5b'
 return [extract(ROOT/'master-round-5/assets/RuLive-Master.glb',d['base']),extract(ROOT/'master-round-6-fit/assets/Livingston-fit.glb',d['sha256'])]
if __name__=='__main__':
 base,fit=hosts()
 out=[]
 for r in rows(P/'approaches.csv'):
  for off in [1.,3.5]:
   k='near' if off==1 else 'far'
   pt=np.array([float(r['E']),float(r['N'])])-origin+off*np.array([float(r['outward_E']),float(r['outward_N'])])
   out.append([r['v1'],r['along_m'],off,*np.round(pt+origin,4),r[k+'_n'],r[k+'_H'],*base(pt),*fit(pt)])
 table('approach.csv','face station distance E N observations Hnearby H5 mesh5 Hfit meshfit',out)
 for k in [1,3.5]:
  print(k,len(out)//2,[sum(r[2]==k and r[j]!='' for r in out) for j in (7,9)])
 if (R/'contacts.csv').exists():
  out=[]
  for r in rows(R/'contacts.csv'):
   pt=np.array([float(r['E']),float(r['N'])])-origin
   out.append([r['id'],r['H'],*base(pt),*fit(pt)])
  table('site.csv','id proposed_H H5 mesh5 Hfit meshfit',out)
  coverage=[]
  for r in rows(R/'contacts.csv'):
   if not r['id'].startswith('P'):continue
   origin_pt=np.array([float(r['E']),float(r['N'])])-origin
   for along in [-.31,.31]:
    for off in [-.39,.39]:
     p=origin_pt+np.array([along,off])@basis(int(r['id'][1:4]))[1]
     coverage.append([r['id'],along,off,*(p+origin),float(r['H']),*base(p),*fit(p)])
  table('feet.csv','id along outward E N proposed_H H5 mesh5 Hfit meshfit',coverage)
