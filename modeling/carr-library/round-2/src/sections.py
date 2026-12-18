from measure import load,rot
from contact import *
from form import *
from PIL import ImageDraw,ImageFont
from pathlib import Path
p,f=load('Carr entrance')
q=rot(p,155.9)
x,y,z=q.T
# orientation chosen from the solid beam lines at the two ends, translate
# from the midpoints of the interior blades and the established facade.
X=x+20.73
D=z-3.72
Hscan=y+seat-.070
print('Raw axes and extent',p.min(0),p.max(0),'faces',len(f))
print('Station, depth, height bounds',np.min([X,D,Hscan],1),np.max([X,D,Hscan],1))
records=[]
def test(name,axis,mask,target,tol=.18):
 a=axis[mask&(abs(axis-target)<tol)]
 if len(a):
    records.append([name,len(a),target,*np.quantile(a,[.1,.5,.9]),np.median(a)-target])
for i,t in enumerate([1.34,13.70,15.14,27.41,28.85,W-1.50]):
 test(('hold' if i in [0,5] else 'fit')+'_pier_'+str(i),X,(y>1.2)&(y<3.82)&(z>1.8),t)
for i,t in enumerate([4,11,18,24,31,38]):
 k=abs(X-t)<2.8
 test('floor_'+str(i),Hscan,k&(abs(z)<2),seat+fall(t))
 test('pocket_'+str(i),Hscan,k&(abs(z)<2)&(y>4.65),soffit+.154)
 test('beam_'+str(i),Hscan,k&(z>3.0)&(z<3.4)&(y<4.62),soffit)
 test('glass_fragment_'+str(i),D,k&(y>1.2)&(y<3.4),sill,.25)
for i,t in enumerate([-5.635,-4.27,-2.905]):
 test('rib_'+str(i),D,(y>4.50)&(y<4.64),t)
table('registration.csv','control support R2 scan_p10 scan_median scan_p90 median_delta_m',records)
print('Pier residuals',[(a[0],round(a[-1],3)) for a in records[:6]])
# Reopen actual flags, soffit, walls and pier sections in the same station frame.
ts=np.concatenate([t for n,m,t in read(ROOT/'model.glb',lambda n:n.startswith('RUL_CARR'))])
ts[:,:,0]=W-ts[:,:,0]
ts[:,:,1]-=L
ink='#142f43'
rust='#bb482a'
paper='#f9f7ef'
def title(pt,s,size=21,col=ink):
 d.text(pt,s,font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',size),fill=col)
im=Image.new('RGB',(1620,1100),paper);d=ImageDraw.Draw(im)
title((50,32),'4147    /    Arcade through all three spans     •     SW view, v7 to v6',34)
title((50,91),'Rust   scan sample band      /      Navy   exported section      /      Green   consolidated grade      /      All axes in metres')
site6=Site(site(FIT))
def cut(idx,station,org,scale,lo,hi):
 a,b=org
 def plot(u,h):return (a+(u-lo)*scale,b-(h-seat)*scale)
 for h in [seat,soffit,soffit+.154]:
    d.line([plot(lo,h),plot(hi,h)],'#d1d2c6',1)
 pos=[X,D][idx];across=[D,X][idx]
 k=(abs(across-station)<.22)&(pos>lo)&(pos<hi)&(y<5.35)
 d.point([plot(u,h) for u,h in zip(pos[k],Hscan[k])],rust)
 for tri in ts[(ts[:,:,1-idx].min(1)<station)&(ts[:,:,1-idx].max(1)>=station)]:
    ends=[]
    for p,q in zip(tri,np.roll(tri,1,0)):
        if (p[1-idx]<station)!=(q[1-idx]<station):
            t=p+(q-p)*((station-p[1-idx])/(q[1-idx]-p[1-idx]))
            ends.append(plot(t[idx],t[2]))
    if len(ends)==2 and all(b+scale*.55>f[1]>b-scale*5.35 and a<=f[0]<=a+scale*(hi-lo) for f in ends):d.line(ends,ink,2)
 line=[]
 for u in np.arange(lo,hi,.06):
    h,_=site6.hit(ne.pos(*([u,station] if idx==0 else [station,u])))
    if h:line.append(plot(u,h))
 d.line(line,'#00815f',2)
cut(0,-2.24,(50,343),35,0,W)
title((48,380),'01    Along soffit at d = −2.24 m.  Six fields of sixteen pockets.  H40.150 beam and H40.304 pocket.  Paving datum H35.650.')
cut(1,39.8,(53,978),88,-8,1.9)
title((52,456),'02    Cross-section near Dining     /     x = 39.8 m',26)
title((52,1020),'Behind glass      −7.10 m                                               Edge      −0.18 m      →   lawn')
title((998,480),'03    Relative underside check',26)
for j,row in enumerate([i for i in records if i[0].startswith('pocket')]):
 title((1000,535+40*j),f"Field {j+1}     median H{row[4]:.3f}      Δ {row[-1]*1000:+.0f} mm")
title((997,825),'Rust points are within 0.22 m of each cut.\nGaps include incomplete glass and occlusion.\nThe scan has no absolute vertical datum.\nThe high end still needs a survey tie to lawn.\nSee registration.csv for support and spread.',22)
im.save('previews/Sections.png')
# Plan trace independent of the prior ortho sheet
im=Image.new('RGB',(1110,1010),paper);d=ImageDraw.Draw(im)
title((48,35),'4147    /    Grid north ↑      •      Original ring and R2 deck',30)
def point(a):
 e,n=a
 return (100+(e-155270)*13,120+(187560-n)*13)
for n,m,t in read(ROOT/'model.glb',lambda n:n.endswith('R01_Deck')):
 for q in t[:8]:d.line([point(a) for a in grid(q[:2,:2])],ink,10)
d.line([point(a) for a in en], '#e7b042',3)
for j,p in enumerate(en[:-1]):title(point(p),str(j))
for k in [(-.18,'#087366'),(sill,rust)]:
 d.line([point(grid(ne.pos(a,k[0]))) for a in [1.34,W-1.5]],k[1],4)
title((75,966),'Gold   GIS     /     Navy   deck     /     Green   landing     /     Rust   inner glass')
im.save('previews/Overlay.png')
