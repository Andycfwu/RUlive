"""North-up maps from the actual aligned one-metre exchange rasters."""
from core import *
import sample,pyproj,shapely as sh
from PIL import Image,ImageDraw,ImageFont,ImageColor
from scipy.ndimage import gaussian_filter
def rgb(c):return ImageColor.getrgb(c)
def font(n,bold=False):
    return ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial'+(' Bold' if bold else '')+'.ttf',n)
def run():
    keys=pick([])
    b=np.array([bounds(k) for k in keys])
    w,s=b[:,:2].min(0);e,n=b[:,2:].max(0)
    step=26
    width=(e-w)//250*step;height=(n-s)//250*step
    stride=width+60
    ink='#183043';sub='#496074';paper='#f9f9f6'
    img=Image.new('RGB',(stride*2+44,height+270),paper)
    d=ImageDraw.Draw(img)
    def label(x,y,t,size=16,c=ink,bold=False,anchor='la'):
        d.text((x,y),t,fill=c,font=font(size,bold),anchor=anchor)
    label(42,22,'Rutgers   /   Five-campus terrain',32,bold=True)
    label(img.width-42,37,'GEO    •    ROUND 10    /    LOCAL BUILD',15,sub,True,'ra')
    label(42,69,f'{len(keys)} shared-grid cells     ·     250 m sides     ·     1 m rasters     ·     EPSG 6526     ·     North up',17,sub)
    top=146
    def pt(i,x,y):return 52+i*stride+(x-w)*step/250,top+(n-y)*step/250
    for i,title in enumerate(['01    Surface evidence','02    Elevation    /    NAVD88 metres']):
        left=52+i*stride
        label(left,107,title,21,bold=True)
        d.rectangle((left,top,left+width,top+height),'#e7ecef')
    palette=np.array(list(map(rgb,['#202327','#007f8a','#dcc9a9','#573783','#cc3c52','#eda335'])),dtype='u1')
    ramp=np.array(list(map(rgb,['#334f70','#4996a1','#95bbac','#cdd39f','#dfba78','#b27551','#825054'])))
    breaks=[0,8,16,24,32,40,48]
    for k in keys:
        z,m=sample.grids(k);x,_,_,y=bounds(k)
        z=np.where(z==F,0,z)
        gy,gx=np.gradient(gaussian_filter(z,1.25))
        shade=np.clip(1+.9*(gx-gy),.52,1.42)
        colors=np.stack([np.interp(z,breaks,line) for line in ramp.T],axis=2)
        mod=np.clip(colors*shade[:,:,None],0,255).astype('u1')
        mod[np.isin(m,[0,4])]=rgb('#fcf8fa')
        for i,arr in enumerate([palette[m],mod]):
            tile=Image.fromarray(arr).resize((step,step),Image.Resampling.BOX)
            img.paste(tile,tuple(map(round,pt(i,x,y))))
    crs=pyproj.Transformer.from_crs(4326,6526,always_xy=True)
    shapes=[sh.transform(sh.geometry.shape(f['geometry']),crs.transform,interleaved=False) for f in read(REG/'campus-areas.geojson')['features']]
    names=['Livingston','Busch','College Avenue','Cook','Douglass']
    for i in range(2):
        for g in sh.get_parts(sh.union_all(shapes).simplify(6)):
            for line in [g.exterior,*g.interiors]:
                d.line([pt(i,x,y) for x,y in line.coords],fill='#3b5361',width=1)
        for name,(x,y,k) in zip(names,read(SEED)['centers'].values()):
            u,v=pt(i,x,y)
            d.ellipse((u-4,v-4,u+4,v+4),ink,paper,2)
            dx=9 if name!='Douglass' else -9
            if name=='Livingston':dx=-9
            d.text((u+dx,v),name,ink,font=font(16,True),anchor='lm' if dx>0 else 'rm',stroke_width=2,stroke_fill=paper)
        x0,y0=pt(i,w,s)
        for q in range(2):d.rectangle((x0+14+q*step*2,y0-30,x0+14+(q+1)*step*2,y0-25),ink if q==0 else paper,ink)
        label(x0+14,y0-22,'0',13)
        label(x0+14+4*step,y0-22,'1 km',13,anchor='ra')
        for h in range(int((s+1999)//2000)*2000,n,2000):
            left,yy=pt(i,w,h)
            label(left-4,yy,str(h//1000),13,sub,anchor='rm')
        for h in range(int((w+1999)//2000)*2000,e,2000):
            xx,yy=pt(i,h,s)
            label(xx,yy+4,str(h//1000)+' km E',13,sub,anchor='ma')
    base=top+height+37
    for j,(index,name) in enumerate([(1,'Class 2'),(2,'3DEP DEM'),(3,'R8'),(5,'Outer tie'),(4,'Cutout'),(0,'Unknown')]):
        left=52+[0,114,240,317,432,535][j]
        d.rectangle((left,base,left+15,base+15),tuple(palette[index]))
        label(left+21,base,name,15)
    for j,c in enumerate(ramp):
        x=52+stride+j*90
        d.rectangle((x,base,x+89,base+13),tuple(c))
        label(x,base+17,str(breaks[j])+('+' if j==6 else ''),14)
    label(52,base+52,'Dark outline shows the REG planning area. Grey marks land outside active cells. Small openings may disappear at this scale.   /   USGS 3DEP 2023–25, REG, R8',15,sub)
    buf=io.BytesIO();img.save(buf,'PNG')
    put(O/'coverage.png',buf.getvalue())
if __name__=='__main__':run()
