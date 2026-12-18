"""Separate first returns and hypothesized target pieces on the reopened meshes.
Selection uses material, plan zone and design elevations, never per-sample residual.
"""
from intersect import *
from heights import looking_down
cells,labels=rows();labels=np.asarray(labels)
out=[]
def stats(key,assembly,kind,observations,values):
 ok=np.isfinite(values)
 e=values[ok]-observations[ok]
 pct=np.percentile(e,[10,50,90]) if len(e) else ['']*3
 out.append([key,assembly,kind,len(values),len(e),sum(~ok),*pct,sum(abs(e)<=.2),sum(abs(e)>.2),max(abs(e)) if len(e) else ''])
for edition,folder in [('R2','../round-2/'),('R3','')]:
 H,n=whole(folder+'model.glb');B,b=whole(folder+'bridge/model.glb')
 hall,bridge=looking_down(H,n),looking_down(B,b)
 x,y,z=H.mean(1).T
 top=np.cross(H[:,1]-H[:,0],H[:,2]-H[:,0])[:,2]>1e-8
 def mat(*k):return np.isin(n,['RUL_DIN_'+m for m in k])
 def height(h):return np.abs(z-h)<.001
 caps=mat('Cap')
 masks={1:mat('Roof')&height(39.749),2:mat('Roof')&height(44.080),6:mat('Green')&height(51.773),9:caps&height(45.303),
  10:((mat('Green','Fold','Stone')&(x>21.65)&(z>40)&(z<42.7)&(y<-37.2)&(y>-58))|(caps&height(42.425))),
  11:mat('Red')&(x<0),12:mat('Roof')&height(39.88),13:mat('Red')&(x>0),14:caps&height(43.31),15:mat('Green')&(x>26.5),16:caps&height(42.43),17:caps&height(42.26),
  21:caps&height(45.09),22:mat('Red')&(x>0),23:mat('Bead')&height(47.666)}
 for k in [3,4,5,7,8]:masks[k]=mat('Green')&(x<1)&(z<51)
 for k in [18,19,20]:masks[k]=mat('Green')&(x>14)&(x<25.4)
 strip=looking_down(B[b=='RUL_BRIDGE_Roof'],b[b=='RUL_BRIDGE_Roof'])
 for k in range(1,24):
  key='R%02d'%k
  selector=masks[k]&top;piece=looking_down(H[selector],n[selector])
  pts=cells[labels==key]
  values=[]
  for u,v,z0,_ in pts:
   def hit(func):
    t,_=func([u,v]);return np.nan if t==None else t
   a=hit(hall);p=hit(piece)
   values.append([a,np.fmax(a,hit(bridge)),p,np.fmax(p,hit(strip)) if k==2 else p])
  for tag,r in zip(['highest_hall','highest_with_bridge','piece_hall','piece_with_bridge'],np.array(values).T):stats(key,edition,tag,pts[:,2],r)
write('roof-pieces.csv','patch round selection samples hits misses p10 median p90 within_20cm outside_20cm max_abs',out)
