from mesh import *
from portals import *
def sign(f,l,r,z,h,o):
 face('Letter',[f.pt(x,o,y) for x,y in [(l,z),(r,z),(r,z+h),(l,z+h)]],np.array([[0,1],[1,1],[1,0],[0,0]]))
def glass(f,l,r,b,t,n,rows,depth=-.16,fin=.1):
 s=f.slab
 for j in range(n):
  a=l+j*(r-l)/n;c=a+(r-l)/n
  s('Sky' if j%4==1 else 'Glass',a,c,b,t,depth-.04,depth)
 for x in np.linspace(l,r,n+1):
  s('Seal',x-.04,x+.04,b,t,depth-.02,depth+.025)
  s('Frame',x-.022,x+.022,b,t,depth+.025,depth+.084)
 for z in np.linspace(b,t,rows+1):
  s('Seal',l,r,z-.044,z+.044,depth-.007,depth+.04)
  s('Frame',l-.02,r+.02,z-.023,z+.023,depth+.04,fin)
def facade(f,x,y,b,h):
 w=f.w;s=f.slab
 mat='Stone'
 holes=[]
 def opening(l,r,z,t,n,rows,fin=.105):
  holes.append((l,r))
  s(mat,l,r,b,z,-.27,0);s(mat,l,r,t,h,-.27,0)
  glass(f,l,r,z,t,n,rows,fin=fin)
 if y>98 and w>14:
  # Local distance from the left jamb as seen from Joyce Kilmer
  opening(1.1,1.85,b+.67,h-1.2,1,5)
  opening(5.4,13.56,b+.7,h-1.22,7,5,fin=.36)
  opening(13.96,16.68,b+.1,h-1.22,2,5,fin=.31)
  left,right=S.opening
  holes.append((23.35+left,23.35+right))
  s('Stone',23.35+left,23.35+right,b+2.64,h,-.27,0)
  curtain(S)
  canopy(sign)
 elif abs(x-56.4)<.01 and w>12:
  mat='Brick'
  opening(4.4,5.6,b+.15,h-2.1,1,6)
  opening(6.2,w-1.65,b+.15,h-2.1,8,6,fin=.34)
  opening(w-1.22,w-.25,b+.15,h-2.1,1,6)
  s('Stone',0,w,h-2.08,h-1.48,0,.046)
  sign(f,.65,10.6,h-.98,.49,.028)
 elif 25<y<26 and 58<x<63:
  l,r=P.opening
  holes.append((w/2+l,w/2+r))
  s('Stone',w/2+l,w/2+r,43.19,h,-.27,0)
  curtain(P)
 elif 57.4<x<58.1 and 25.35<y<25.7:
  return_lights(f,b,w)
  return
 elif 18<y<35 and x>64 and w>7:
  if x<69:
   return_lights(f,b,.89)
   holes.append((0,.89))
  opening(1.1,w-1.1,b+.84,h-.34,6,7,fin=.12)
  screen(f,1.1,w-1.1,b+.84,h-.34)
 elif w>6 and x<5 and y<40:
  opening(1.2,w-1.2,b+.96,min(h-.45,b+5.9),round(w/1.55),6)
 elif w>8 and y<90:
  for j in range(max(1,int(w/11))):
   a=w/max(1,int(w/11))
   opening(a*j+1.6,a*(j+1)-1.6,b+.98,b+3.92,max(3,round((a-3)/1.55)),5)
 elif 2.8<w<4.2 and y>45 and (x<23 or x>66):
  opening(.28,w-.28,b+.28,min(b+3.3,h-.2),2,5)
 prev=0
 for l,r in holes+[(w,w)]:
  s(mat,prev,l,b,h,-.27,0);prev=r
 if not (y>98 or 25<y<26):s('Base',0,w,b,b+.14,-.03,.024)
def maps():
 rng=np.random.default_rng(4160)
 out={}
 for m,nx,ny in [('Stone',2,2),('Brick',5,13),('Base',3,3)]:
  y,x=np.indices((512,512))
  v=y*ny/512;u=x*nx/512+((v//1)%2)*(.5 if m=='Brick' else 0)
  joint=np.minimum(abs(v-v.round())/ny,abs(u-u.round())/nx)
  noise=rng.normal(size=x.shape)
  mask=np.clip((.006-joint)*420,0,1)
  c=np.array(list(bytes.fromhex(colors[m])))
  a=c+rng.normal(0,5 if m!='Brick' else 12,(ny,nx,1))[v.astype(int),u.astype(int)%nx]+noise[:,:,None]*5
  a+=mask[:,:,None]*(46 if m=='Brick' else -39)
  z=mask*1.55+noise*.045
  normal=np.dstack([np.roll(z,-1,1)-np.roll(z,1,1),np.roll(z,1,0)-np.roll(z,-1,0),np.ones_like(z)*2])
  normal/=np.linalg.norm(normal,axis=2)[:,:,None]
  out[m]=dict(baseColorTexture=Image.fromarray(np.clip(a,0,255).astype('uint8')),normalTexture=Image.fromarray(((normal+1)*127.5).astype('uint8')))
 im=Image.new('RGBA',(2048,160),(255,255,255,0))
 ImageDraw.Draw(im).text((1024,80),'LIVINGSTON STUDENT CENTER',font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',128),anchor='mm',fill='white')
 out['Letter']=dict(baseColorTexture=im.crop(im.getbbox()))
 return out
