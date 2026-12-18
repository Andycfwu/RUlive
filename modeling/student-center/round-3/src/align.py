"""Approximate pinhole fit. Landmark clicks on 720 px wide photo previews."""
import numpy as np,json
from entries import S
def street(x,d,h):return S.pt(x,d,h)
cams=json.load(open('src/cameras.json'))
def solve(name,start,marks):
 h=362 if name=='street' else 479
 a=np.array([p for p,x,y in marks]);b=np.array([[x,y] for p,x,y in marks])
 def model(q,report=False):
  u,v,z,yaw,pitch,lens=q
  f=np.array([np.cos(yaw)*np.cos(pitch),np.sin(yaw)*np.cos(pitch),np.sin(pitch)])
  r=np.array([np.sin(yaw),-np.cos(yaw),0])
  d=a-[u,v,z]
  px=(d@np.stack([r,np.cross(f,r)]).T)/(d@f)[:,None]*lens+[360,h/2]
  if report:
   print(name,'residual RMS px',np.sqrt(np.mean((px-b)**2)),'camera',q)
   cams[name]=[[u,v,z],([u,v,z]+f*12).tolist(),np.degrees(2*np.arctan(h/2/lens)),1192 if name=='street' else 1200,600 if name=='street' else 800]
  return np.r_[(px-b).flatten(),(q-start)/[4,5,.45,.3,.3,22]*9]
 q=np.array(start)
 for i in range(60):
  y=model(q)
  j=np.stack([(model(q+t)-y)/.000001 for t in np.eye(6)*.000001]).T
  q+=np.linalg.lstsq(j,-y,rcond=None)[0]*.45
 model(q,True)
solve('entrance',[41.5,110.5,38.25,-1.62,.09,480],[(street(-6.3,4.94,40.86),101,111),(street(.88,4.94,40.86),565,101),(street(-3.55,0,36.67),304,349),(street(.85,0,36.67),485,349),(street(.85,0,39.31),485,242),(street(-6.3,1.66,36.67),185,365),(street(-6.3,1.66,39.4),189,226),(street(-9.78,1.66,41.61),3,134)])
solve('street',[48,124,37.66,-1.62,.17,540],[(street(-6.3,4.94,40.86),462,193),(street(.88,4.94,40.86),618,193),(street(-3.55,0,36.67),476,295),(street(.85,0,36.67),567,295),(street(1.8,5.55,41.66),702,161),(street(-9.78,1.66,41.61),362,188),([34.6,99.55,46.79],602,105),([47.1,99.55,43.5],397,159),([65.76,99.78,41.4],14,192),([65.76,99.78,36.67],8,294)])
solve('court',[73,9,36.85,2.6,.13,480],[([56.4,7.9,35.26],54,319),([56.4,7.9,41.4],65,95),([56.4,25.2,41.4],504,166),([56.4,25.2,35.26],503,306),([63.117,25.69,35.26],627,310),([63.117,25.69,44.49],630,62),([58.25,25.69,35.26],505,307),([54,10,44.7],170,57)])
open('src/cameras.json','w').write(json.dumps(cams,indent=2))
