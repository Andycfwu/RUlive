"""Original repeatable brick and panel finishes. Coordinates are metres."""
from mesh import *
colors.update(Split='b5ada0',Brick='563831',Stone='c2ad99',Base='9f998e',Ashlar='c8b79f',Green='32685e',
              Glass='2c4249',Sky='324954',GlassReed='364447',GlassShade='524e3b',GlassOlive='5c573e',
              GlassTransom='25333a',GlassReturn='2c454a',GlassLow='223237',Opaque='44474a',
              Frame='a0a9ae',Bead='7e878b',Hem='627177',Joint='514a45',Fold='254440',Type='deded8',
              Red='bd1126',Soffit='a30e20',Claret='75081a')
def maps():
 rng=np.random.default_rng(4160)
 maps={}
 for m,w,h,nx,ny in [('Brick',1024,512,10,18),('Stone',512,512,6,3),('Base',512,512,3,2),('Ashlar',512,512,2,3),('Split',256,128,2,2)]:
  brick=m=='Brick'
  y,x=np.indices((h,w))
  fine=rng.normal(size=x.shape)
  grain=np.array(Image.fromarray(rng.normal(size=(h//6,w//6)).astype('f')).resize((w,h)))
  u=x/w*nx;v=y/h*ny
  if brick:u+=.5*((v//1)%2)
  base=np.array(list(bytes.fromhex(colors[m])))
  facecolor=base+rng.normal(0,8 if brick else 1.7,(ny,nx,1))+rng.normal(0,3 if brick else 1,(ny,nx,3))
  a=facecolor[v.astype(int),u.astype(int)%nx]
  dx=abs(u-u.round())/nx*(2.4 if brick else 1.8)
  dy=abs(v-v.round())/ny*(1.2 if brick else 1.8 if m=='Stone' else 1.5)
  joint=np.minimum(dx,dy)+(.00065 if brick else .0002)*grain
  mask=np.clip(((.006 if brick else .004)-joint)/(.003 if brick else .0026),0,1)
  grout=np.array([168,153,136]) if brick else base-51
  val=a*(1-mask[:,:,None])+grout*mask[:,:,None]
  val+=((fine*6+grain*4) if brick else (fine*4+grain*2))[:,:,None]
  bump=mask*1.1+fine*.038+grain*.065
  if m=='Split':
   # Rough quarried face, two 300 mm courses. Periodic multiscale fractures.
   roughface=grain*12+fine*7
   for scale in (8,16,32):
    noise=rng.standard_normal((h//scale,w//scale))
    roughface+=np.repeat(np.repeat(noise,scale,0),scale,1)*3
   grout=np.clip((.015-np.minimum(abs(u-u.round())*.6,abs(v-v.round())*.30))/.012,0,1)
   val+=(roughface-36*grout)[:,:,None]
   bump=grout*1.28-roughface*.022
  normal=np.dstack([np.roll(bump,-1,1)-np.roll(bump,1,1),np.roll(bump,1,0)-np.roll(bump,-1,0),np.ones_like(bump)*2])
  normal/=np.linalg.norm(normal,axis=2)[:,:,None]
  rough=np.zeros((h,w,3),'uint8')
  rough[:,:,1]=np.clip(202+mask*18+grain*8+fine*3,0,255)
  maps[m]=dict(baseColorTexture=Image.fromarray(np.clip(val,0,255).astype('uint8')),
               normalTexture=Image.fromarray(((normal+1)*127.5).astype('uint8')),
               metallicRoughnessTexture=Image.fromarray(rough))
 return maps
def sign(f,l,r,z,h,o,title=None,ink='Type',border=1):
 """Extract generated typography boundaries. Triangulate caps and build individual metal returns."""
 font=ImageFont.truetype('/System/Library/Fonts/Optima.ttc' if f is S else '/System/Library/Fonts/Avenir.ttc',220,index=0)
 label=title or 'LIVINGSTON STUDENT CENTER'
 if title:font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Brush Script.ttf',174)
 im=Image.new('L',(4500,320))
 ImageDraw.Draw(im).text((10,8),label,font=font,fill=255,stroke_width=2 if f is S else border)
 im=im.crop(im.getbbox())
 raster=np.array(im)>127
 polys=[]
 for i,row in enumerate(raster[::-1]):
  for a,b in np.flatnonzero(np.diff(np.r_[False,row,False])).reshape(-1,2):
   polys.append(box(int(a),i,int(b),i+1))
 shape=sh.union_all(polys).simplify(2.4 if title else 1.28)
 for p in sh.get_parts(shape):
  if p.area<8:continue
  p=orient(p)
  rings=[np.array(q.coords[:-1])*[(r-l)/im.width,h/im.height]+[l,z] for q in [p.exterior,*p.interiors]]
  a=np.vstack(rings)
  back=o-.009;front=o+(.005 if title else .033)
  for ids in mapbox_earcut.triangulate_float64(a,np.cumsum(list(map(len,rings)),dtype='uint32')).reshape(-1,3):
   for depth,ind in [(front,ids),(back,ids[::-1])]:
    face(ink,[f.pt(x,depth,y) for x,y in a[ind]])
  for ring in rings:
   for (x,y),(a,b) in zip(ring,np.roll(ring,-1,0)):
    face('Bead',[f.pt(x,back,y),f.pt(a,back,b),f.pt(a,front,b),f.pt(x,front,y)])
from entries import S
