from base import *
import mesh
from scipy.stats import binned_statistic
os.chdir('../master-round-6/field-2026-12-17')
out={}
for name,angle in zip(mesh.names,[-24.6,52,32,-29.4]):
 p,i,h=mesh.read(name)
 a=np.radians(angle);q=p[:,[0,2]]@np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
 t=q[i].mean(1);v=p[i]
 normal=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
 y=v[:,:,1].mean(1);w=np.abs(normal[:,1])*.5
 w[np.abs(normal[:,1])<.96*np.linalg.norm(normal,axis=1)]=0
 x,z=t.T
 def heights(mask):
  mask=mask&(w>.00001)
  if not mask.any():return []
  r=y[mask];f=w[mask];order=np.argsort(r)
  return [round(float(f.sum()),2),*np.round(np.interp([.1,.5,.9],f[order].cumsum()/f.sum(),r[order]),3).tolist()]
 bins={}
 if name=='Carr entrance':
  for k in range(-20,21,5):bins[k]=heights((x>=k)&(x<k+5)&(z>-2)&(z<3)&(y<.5))
  bins['entry']=heights((x>7)&(x<20)&(z>1.7)&(z<3.1)&(y<.5))
  bins['outside']=heights((x>7)&(x<20)&(z<-1.5)&(z>-3)&(y<.5))
 if name=='Beck':
  for k in range(-4,8):bins[k]=heights((x>=k)&(x<k+1)&(z>-2.7)&(z<5)&(y<.65))
 if name=='LSC 4':
  for k in range(-16,12,4):bins[k]=heights((x>=k)&(x<k+4)&(y<.45)&(z<1))
 if name=='Beck NE':
  for k in range(-5,5):bins[k]=heights((x>=k)&(x<k+1)&(z<-1.7)&(y<1.5))
 print(name, {k:round(v[2],3) for k,v in bins.items() if v})
 out[name]={'sha256':h,'angle':angle,'bins':bins}
Path('../../master-round-7/assets/scan-profiles.json').write_text(json.dumps(out,indent=2))
