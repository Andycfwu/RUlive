"""Check the overlapping height groups against separate model layers."""
from intersect import *
from heights import looking_down
A=np.load('.work/returns.npy')
a=A[(A[:,3]==6)&(A[:,0]>=3)&(A[:,0]<16)&(A[:,1]>-32)&(A[:,1]<-30.95)]
h=a[(a[:,2]>40.09)&(a[:,2]<40.21)]
l=a[(a[:,2]>38.65)&(a[:,2]<39.07)]
for label,path in [('R2','../round-2/model.glb'),('R3','model.glb')]:
 t,n=whole(path)
 for m,points in [('Cap',h),('Red',l)]:
  mask=(n=='RUL_DIN_'+m)&(np.abs(t[:,:,2].mean(1)-(40.17 if m=='Cap' else 38.85))<(.09 if m=='Cap' else .42))
  hit=looking_down(t[mask],n[mask])
  diff=np.array([height-z for x,y,z,_ in points for height,name in [hit([x,y])] if height!=None])
  print(label,m,len(points),'supported',len(diff),'p10/50/90',np.percentile(diff,[10,50,90]).round(4),'within 0.2',sum(abs(diff)<=.2))
