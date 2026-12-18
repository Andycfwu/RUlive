from frame import *
a=points()
p=a[a[:,3]==2];t=cKDTree(p[:,:2]);g=ground()
C=np.array([-3.8,-3.85])
def line(xy):
 for w in xy:
  i=t.query_ball_point(w,.64)
  z=p[i,2];h,name=g.sample(w)
  print('%5.1f %5.1f %6.3f %s %s'%(*w,h,name.split()[-1][:2],str(np.round(np.median(z),3)) if len(z) else ''))
if __name__=='__main__':
 line([[x,-3.8] for x in range(-39,31,2)])
 line([[x,-3.8+(x+3.8)] for x in range(1,24)])
 line([[-33,y] for y in range(-4,25,2)])
 line([[x,-47] for x in range(40,63,2)])
 for ang in [20,45,90,135,180,240,270,300,330]:
  w=np.array([np.cos(np.deg2rad(ang)),np.sin(np.deg2rad(ang))])
  print(ang,' ',['%.2f'%np.median(p[i,2]) if (i:=t.query_ball_point(C+w*r,.65)) else '-' for r in range(4,19)])
