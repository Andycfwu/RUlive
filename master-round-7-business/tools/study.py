from frame import *
a=points();p=a[a[:,3]==2];t=cKDTree(p[:,:2]);g=ground()
def stats(xy):
 z,m=g.sample(xy);ii=t.query_ball_point(xy,.55)
 return '%s%.2f/%s'%(m.split()[-1][:1],z,'%.2f'%np.median(p[ii,2]) if ii else '-')
if __name__=='__main__':
 for x in [19,39,46,54,81,89,95]:
  print('x',x)
  for y in [range(-6,34,4),range(34,61,3)]: print(' '.join(f'{j}:'+stats([x,j]) for j in y))
 for y in [10,27,35,46,53,64,77,90]:
  print('y',y,' '.join(f'{i}:'+stats([i,y]) for i in [32.8,37.5,40.25,40.48,40.6,46,51.89,52.04,52.22,53,55,60,73,87,96]))
