from controls import *
from terrain import write
f=doors['Dining']
a=np.load('.work/returns.npy')
b=a[(a[:,3]==6)&(a[:,2]>38.45)&(a[:,2]<39.96)]
x,y=((b[:,:2]-f.point())@np.array([f.u,f.v]).T).T
out=[]
for i in range(-1,8):
 p=(abs(x)<6)&(y>=i)&(y<i+1)
 if p.any():out.append([i,i+1,p.sum(),*np.percentile(x[p],[0,4,96,100]),*np.percentile(y[p],[0,100]),*np.percentile(b[p,2],[5,50,95])])
write('canopy.csv','from_m to_m raw_class6 x_min x04 x96 x_max d_min d_max H05 H50 H95',out)
# High band over lower red roof. Keep raw classes separate from raster patch labels.
s=[]
for u in range(3,16):
 p=a[(a[:,3]==6)&(a[:,0]>u)&(a[:,0]<u+1)&(a[:,1]>-32.0)&(a[:,1]<-30.95)]
 hi=p[(p[:,2]>40.09)&(p[:,2]<40.21)]
 lo=p[(p[:,2]>38.65)&(p[:,2]<39.07)]
 s.append([u,u+1,len(p),len(hi),*np.percentile(hi[:,1],[0,50,100]),np.median(hi[:,2]),len(lo),np.median(lo[:,2]) if len(lo) else None])
write('crossbeam.csv','U_start U_end n_class6 n_high V_min V_med V_max H_med n_low low_H_med',s)
