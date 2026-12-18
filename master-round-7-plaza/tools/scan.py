from core import *
sys.path.insert(0,'../master-round-6/field-2026-12-17/tools')
import mesh
root=Path.cwd()
os.chdir('../master-round-6/field-2026-12-17')
p,t,h=mesh.read('LSC 4')
os.chdir(root)
assert h==json.load(open('../master-round-7/assets/scan-profiles.json'))['LSC 4']['sha256']
# Reproduce the 4160 R6 column-plane registration, independently sample horizontal returns.
a,b=p[:,[0,2]].astype(float).T
u=a*np.cos(np.deg2rad(37.5))-b*np.sin(np.deg2rad(37.5))
v=a*np.sin(np.deg2rad(37.5))+b*np.cos(np.deg2rad(37.5))
Q=np.array([[.9999945,-.00331612],[.00331612,.9999945]])
xd=np.c_[v,-u]@Q+[-10.05108839,2.00099938]
pts=([355.427876,685.088946]+(xd+[3.55,1.5])@np.array([[-.80618,.59167],[.59167,.80618]]))
V=np.c_[pts,p[:,1].astype(float)+36.405][t]
normal=np.cross(V[:,1]-V[:,0],V[:,2]-V[:,0]);w=abs(normal[:,2])*.5
x,d=xd[t].mean(1).T;xyz0=V.mean(1)
sel=(w>.00005)&(2*w>.982*np.linalg.norm(normal,axis=1))&(x>-5.45)&(x<.87)&(d>-1.4)&(d<4.9)&(xyz0[:,2]>36.45)&(xyz0[:,2]<36.89)
g=Ground([(n,en(a['POSITION'])[i]) for n,a,i in glb(Path('assets/Livingston.glb'),surface)])
out=[]
for i in range(-1,5):
 ids=sel&(d>=i)&(d<i+1)
 if not ids.any():continue
 q=xyz0[ids];H=np.array([g.hit(z[:2])[0] for z in q]);diff=H-q[:,2]
 out.append([i,i+1,len(q),round(w[ids].sum(),3),*np.round(np.percentile(diff,[10,50,90]),4)])
print(out)
with open('assets/scan.csv','w') as f:
 wr=csv.writer(f);wr.writerow(['d0','d1','triangles','area_m2','export_minus_scan_p10','p50','p90']);wr.writerows(out)
