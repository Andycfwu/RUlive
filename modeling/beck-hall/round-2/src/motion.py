"""Reproject stationary patches through the low audit pass. Compare RGB over time."""
from data import *
from PIL import Image,ImageDraw,ImageFont
out=ROOT/'previews'
shots=json.loads((out/'audit.json').read_text())
def warp(cam,p):
    eye=np.array(cam['eye'])
    f=np.array(cam['target'])-eye
    f/=np.linalg.norm(f)
    right=np.cross(f,[0,1,0])
    right/=np.linalg.norm(right)
    up=np.cross(right,f)
    a=p-eye
    pix=([512,320]+(a@np.stack([right,-up]).T)/(a@f)[:,None]*(320/np.tan(np.deg2rad(cam['fov']/2))))
    return np.floor(pix).astype(int)
def samples(offsets,h):
    return gl([edge(0).pt(x,h,d) for d in offsets for x in np.arange(2.64,7.9,.04)
               if min(abs(x-s) for s in [2.53,4.33,6.13,7.93])>.08])
tests={'stone':samples(np.arange(.06,.60,.045),37.895),'sill':samples([-.055,-.025,0],37.908)}
frames=[]
stats=[]
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',19)
for j in range(41):
    sheet=Image.new('RGB',(1280,442),'#192e3b')
    draw=ImageDraw.Draw(sheet)
    for i,prefix in enumerate(['Before-','']):
        key=prefix+'Move%02d'%j
        im=Image.open(ROOT/'.work'/(key+'.png')).convert('RGB')
        assert im.size==(1024,640)
        draw.text((16+i*640,8),('Round 1' if i==0 else 'Round 2')+'   /   F000     •     %02d of 41'%(j+1),'white',font=font)
        sheet.paste(im.resize((640,400),Image.Resampling.LANCZOS),(640*i,42))
        for name,p in tests.items():
            x,y=warp(shots[key],p).T
            use=(x>=4)&(x<1020)&(y>=4)&(y<636)
            samples_rgb=np.full((len(x),3),np.nan)
            samples_rgb[use]=np.asarray(im)[y[use],x[use]]
            stats.append((i,name,samples_rgb))
    frames.append(sheet)
for i in range(2):
    for name in tests:
        ts=np.stack([t for a,b,t in stats if a==i and b==name])
        ts=ts[:,np.isfinite(ts[:,:,0]).sum(0)>=4]
        diff=(np.nanmax(ts,0)-np.nanmin(ts,0)).max(1)
        print('Round',i+1,name,len(diff),'stations with >=4 samples, RGB temporal range median/p95/max',np.quantile(diff,[.5,.95,1]),'over 10 levels',sum(diff>10))
        if i: assert np.quantile(diff,.95)<10
frames[0].save(out/'Motion.webp',save_all=True,append_images=frames[1:]+frames[-2:0:-1],duration=160,loop=0,quality=92)
print('41 paired frames at 0.17 m stations, 6.80 m total, H38.105, moving replay at 160 ms intervals')
