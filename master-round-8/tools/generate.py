"""Livingston site revision. Local horizontal dimensions and absolute NAVD88 metres."""
from site8 import *
from canopy import detect
from probe import prior
from scan_fit import scan_fit
from shapely.geometry import Polygon, box
from scipy.interpolate import CubicSpline
f=surface()
p=np.load(work/'cloud.npy',mmap_mode='r')
images=np.load(work/'bands.npy',mmap_mode='r')
assets=[];views={};contacts=[];details=[]
def rnd(q):return np.round(q,5).tolist()
def add(label,name,k,u,v,yaw,src,dim,confidence='verified',missing='exact station and dimensions',**extra):
    q=world(k,u,v);h,n=f.sample(q)
    assert np.isfinite(h),label
    ref=name if name.startswith('LIV-') else 'LIV-'+name
    a=dict(id=ref,type=label,zone=zone(*q),xy=rnd(q),H=round(h,5),yaw=yaw,source=src,
           dimensions=dim,confidence=confidence,support=n,missing=missing,**extra)
    assets.append(a)
    return a
def probe(a,uv):
    # uv = local +X, +Z in model space
    o,m=frame(*a['xy'],a['yaw'])
    q=np.array(uv)*[1,-1]@m+o
    z,labels=f.query(q)
    assert np.isfinite(z).all(),a['id']
    for pt,h,n in zip(q,z,labels):
        contacts.append(dict(id=a['id'],E=round(pt[0]+155000,5),N=round(pt[1]+187000,5),surface=n,H=round(h,5)))
    return rnd(z-a['H'])
def fixture(label,name,k,u,v,yaw,src,dims,foot,**kwargs):
    a=add(label,name,k,u,v,yaw,src,dims,**kwargs)
    if label=='bench':
        uv=[[i*.747,j*.193] for i in [-1,1] for j in [-1,1]]
        a['feet']=probe(a,uv)
        assert max(map(abs,a['feet']))<.14
    else:
        theta=np.arange(16)*np.pi/8
        a['rim']=probe(a,np.c_[np.cos(theta),np.sin(theta)]*foot)
    return a
def sheet(a,shape,k,tile,repeat,angle=0,lift=.004):
    # Clip to each underlying terrain triangle. Stay on the finish layer,
    # never bridge an edge or extrapolate the centre grade over a footprint.
    o,m=frames[k];q=np.array(shape.exterior.coords)@m+o
    poly=Polygon(q);uv0=point(k,np.array(a['xy']))
    a['parts']=[];a['tile']=tile
    for i in f.tree.query(poly,predicate='intersects'):
        clip=sh.intersection(poly,f.polys[i])
        if clip.area<1e-9:continue
        for tri in sh.get_parts(sh.constrained_delaunay_triangles(clip)):
            xy0=np.array(tri.exterior.coords)[:3]
            h=f.t[i,2,2]+(xy0-f.t[i,2,:2])@f.slope[i]
            if f.sample(xy0.mean(0))[0]-h.mean()>.001:continue
            uv=(point(k,xy0)-uv0)@frame(0,0,angle)[1].T/repeat+.5
            a['parts'].append(rnd(np.c_[xy0[:,0]-235,h-35+lift,849-xy0[:,1],uv]))
    assert a['parts'],a['id']
def detail(label,name,k,x,y,w,d,tile,src,round_=False,rot=0,miss='centre, dimensions and function'):
    a=add(label,name,k,x,y,round(np.degrees(np.arctan2(*frames[k][1][0,::-1]))+rot,4),src,[w,d,.004],missing=miss)
    if tile=='seam': a['confidence']='inferred' # Joint type is visible but the exact repeat is not.
    shape=sh.Point(x,y).buffer(w/2,quad_segs=12) if round_ else box(x-w/2,y-d/2,x+w/2,y+d/2)
    sheet(a,shape,k,tile,[w,d],rot,.004 if name.startswith('SC-') else .009)
    return a
def view(id,key,k,x,y,tx,ty,eye,target,deg):
    def gl(q,h):return rnd([q[0]-235,h-35,849-q[1]])
    q=world(k,x,y)
    views.setdefault(id,[]).append([key,gl(q,f.sample(q)[0]+eye),gl(world(k,tx,ty),target),deg])
def court():
    src='IMG_0972,0973 + NJ2025'
    for side,s in [('E',1),('W',-1)]:
        for i,v in enumerate([21.82,24.16]):
            fixture('bench','CL-'+side+str(i+1),'club',s*1.955,v,144 if s<0 else -36,src,[1.84,.61,.87],.06)
        fixture('fluted pot','CL-'+side+'P','club',s*2.04,19.92,54,src,[.75,.75,1.29],.22)
    for name,k,u,v,yaw,img in [('CL-BIN','club',-2.05,1.28,54,'0972'),('DI-BIN','dining',-2.15,14.49,-36,'0970')]:
        fixture('litter basket',name,k,u,v,yaw,'IMG_'+img,[.63,.63,1.03],.253)
    scan=scan_fit()
    for j,(u,v) in enumerate(scan[:2]):
        src0='Beck.glb + IMG_0976,0977'
        previous=[r for *_,r,q,t in records() if r.get('site')=='beck' and t=='planter' and abs(float(r['local_out'])-2.18)<.01]
        r=next(r for r in previous if float(r['local_right'])*u<0)
        add('relocated pot','BE-P'+str(j+1),'beck',u,v,0,src0,[.802,.802,1.19],moveFrom=[*rnd(xy(r)),float(r['base_H'])],missing='rim height, substrate and cluster registration')
    for j,(u,v) in enumerate(scan[2:]):
        fixture('litter basket','BE-BIN'+str(j+1),'beck',u,v,-36.12,'Beck.glb + IMG_0976,0977',[.63,.63,1.03],.253)
    detail('drain grate','CL-GR','club',-.52,9.98,.49,.49,'grid',src)
    detail('round lid','HD-LID','abc',-105.56,-129.05,.69,.69,'iron','IMG_0994 + NJ2025',True)
    for j,x in enumerate([153.57,155.13]):
        detail('square cover','C-LID'+str(j+1),'abc',x,10.65,.409,.409,'square','IMG_1020')
    # The Club path has narrow side panels, with cross joints at the benches.
    for i,v in enumerate([20.75,23.03,25.36,27.7]):
        detail('scored joint','CL-J'+str(i),'club',0,v,4.46,.017,'seam','IMG_0973',miss='panel chainage and width')
    for i,u in enumerate([-1.58,1.58]):
        detail('scored joint','CL-L'+str(i),'club',u,24.1,.017,8.4,'seam','IMG_0973',miss='panel chainage and width')
    a=add('brick apron','CL-BR','club',0,11.3,54,src,[12.8,8.5,.004],missing='paver size, radius and outer border')
    brick=sh.Point(-.49,10.05).buffer(6.05,quad_segs=28).intersection(box(-4.61,7.78,7,17))
    sheet(a,brick,'club','brick',[1.6,1.6])
    # Centreline estimated from the coping trace in the orthophoto.
    knots=np.array([[-2.48,19.38],[-4.14,18.67],[-6.12,17.32],[-7.63,15.05],[-8.02,12.3],[-7.75,9.84],[-6.92,7.47],[-5.89,6.1]])
    d=np.r_[0,np.linalg.norm(np.diff(knots,axis=0),axis=1).cumsum()]
    fun=CubicSpline(d,knots);stations=np.linspace(0,d[-1],27)
    c=fun(stations);t=fun(stations,1);t=t/np.linalg.norm(t,axis=1)[:,None]
    side=np.c_[t[:,1],-t[:,0]]
    a=add('curved seat wall','CL-WALL','club',*c[13],54,src,[round(d[-1],3),.42,.585],missing='arc ends, top profile, coursing and wall returns')
    a['edges']=[]
    for i in range(len(c)):
        pair=[]
        for sign in [-1,1]:
            x,y=world('club',*(c[i]+side[i]*sign*.21))
            h,n=f.sample([x,y])
            pair.append(rnd([x-235,h-35,849-y]))
            contacts.append(dict(id=a['id'],E=x+155000,N=y+187000,surface=n,H=h))
        a['edges'].append(pair)
    bed=Polygon(np.vstack([c[2:-1]+side[2:-1]*.20,[[-4.61,7.47],[-4.61,14.84],[-3.76,16.35],[-3.44,17.44]]])).difference(brick)
    a=add('mulch crescent','CL-SOIL','club',-5.88,12.34,54,src,[3.7,10.55,.004],missing='interior border, exact grade and root flares')
    sheet(a,bed,'club','earth',[1.6,1.6])
    for j,(u,v) in enumerate([(-5.74,14.83),(-5.68,8.16)]):
        q=world('club',u,v)
        near=p[(p[:,3]==1)&((p[:,0]-q[0])**2+(p[:,1]-q[1])**2<1.8**2)]
        height=round(float(np.percentile(near[:,2],99)-f.sample(q)[0]),3)
        assert bed.contains(sh.Point(u,v)) and len(near)>90 and 3<height<9
        a=add('multi-stem tree','CL-M'+str(j+1),'club',u,v,54,src+' + NJ2023',[3.56,3.56,height],missing='stem count, spread and base location',probes=len(near))
        probe(a,[[0,0]])
    # Model a planting strip as one mass, not a count of individual ornamental plants.
    a=add('grass border','CL-GRASS','club',3.07,22.29,144,src,[5.6,1.35,.87],missing='species and full bed extents')
    shape=box(2.32,19.49,3.82,25.09)
    sheet(a,shape,'club','earth',[1.5,1.5])
    a['bed']=probe(a,[[u,v] for u in np.linspace(-2.56,2.56,14) for v in [-.39,0,.39]])
    # The light and inlet are at the near end of the existing planting island.
    fixture('banner lantern','DI-LT','dining',2.75,24.5,144,'IMG_0970 + NJ2025',[.87,.87,4.42],.26,missing='post axis and height, foundation, banner orientation')
    detail('drain grate','DI-GR','dining',2.83,26.11,.94,.94,'grid','IMG_0970 + NJ2025')
    view('DIN','Rutgers Club · bench walk','club',.09,29.1,0,0,1.63,36.82,52)
    view('DIN','Club · trees and court','club',-.2,17.8,0,0,1.63,36.68,48)
    view('DIN','Dining · banner and drain','dining',1.12,32.48,-1.1,0,1.66,37.1,55)
    view('C','Street · paving and covers','abc',156.23,4.1,156.55,25,1.65,39.72,67)
    view('BECK','Main door · street furniture','beck',.8,15,.3,.5,1.64,39,57)
    view('A','Henry’s · forecourt','abc',-104.32,-134.03,-105.48,-119,1.64,35.24,55)
def storefront():
    # The corner rack fits beneath the metal canopy, between its cylindrical piers.
    src='IMG_1003,1004 + 4177 R4 E return'
    a=add('wave rack','A-WAVE','abc',-78.30,-1.68,53.6,src,[4.74,.49,.86],missing='final loop count and spacing between anchor plates')
    a['rack']=probe(a,[[x,z] for x in np.linspace(-2.34,2.34,7) for z in [-.21,.21]])
    # Dark squares on the aerial at the two distinct shop entrances, about 22 m apart.
    for name,u,v,ref in [('KITE',-109.09,-10.52,'1002'),('QDOBA',-87.50,-10.23,'1003')]:
        detail('rust cover','A-'+name,'abc',u,v,.69,.69,'rust','IMG_'+ref+' + NJ2025')
    # Single U with two short ends. Corner and cap levels are independent of the grate.
    a=add('return seat wall','A-WALL','abc',-87.44,-14.14,-36.4,'IMG_1003 + NJ2025',[3.68,3.54,.48],missing='rear closure, cap return widths and surface levels')
    a['segments']=[]
    for u,v,w,d in [(-87.44,-14.14,3.68,.47),(-89.045,-12.52,.47,2.76),(-85.835,-12.52,.47,2.76),(-88.76,-10.9,1.04,.47),(-86.12,-10.9,1.04,.47)]:
        x,z=u+87.44,-v-14.14
        a['segments'].append([x,z,w,d,probe(a,[[x+i*w/2,z+j*d/2] for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]])])
    view('A','Qdoba · seating and cover','abc',-87.85,-13.35,-85.92,-4.44,1.59,36.3,60)
    view('A','Qdoba · cycle rack','abc',-74.2,-8.72,-78.92,-1.22,1.63,36.38,63)
    # The landing and three concrete nosings already exist. Only stamp the tread texture.
    detail('lower patio grate','SC-DRAIN','patio',-.135,3.58,.246,.246,'grid','IMG_0957 and field Photo 2')
    for x,end in [(-2.435,'R'),(2.435,'L')]:
        for j in range(3):
            detail('tread texture','SC-'+end+str(j+1),'patio',x,1.75+.32*j,1.526,.078,'tread','IMG_0956–0958',miss='strip width, pattern pitch and true total rise')
    view('LSC','Rutgers Zone · step details','patio',-4.71,4.04,-1.3,1.5,1.59,35.48,62)
def array():
    o,m=frame(546.2,670.1,-36.3)
    frames['east']=(o,m)
    subset=p[(p[:,0]>492)&(p[:,1]>620)&(p[:,1]<715)]
    u,v=((subset[:,:2]-o)@m.T).T
    planes=[]
    for s in [-1,1]:
        take=(abs(u)<48)&(v*s<6.6)&(v*s>0)&(subset[:,2]>42.8)
        x=np.c_[u[take],v[take],np.ones(take.sum())];z=subset[take,2]
        ok=np.ones(len(z),bool)
        for _ in range(4):
            fit=np.linalg.lstsq(x[ok],z[ok],rcond=None)[0]
            res=x@fit-z;ok=abs(res)<.15
        planes.append(dict(fit=rnd(fit),support=int(ok.sum()),p95=round(np.percentile(abs(res[ok]),95),4),rejected=int((~ok).sum())))
    # One continuous row. Fitted roof only, post spacing is explicitly an inference.
    a=add('parking canopy','EAST-PV','east',0,0,-36.3,'NJ2023 split plane + NJ2025 ortho',[94.86,12.34,round(planes[1]['fit'][2]+1.63-f.sample(o)[0],3)],missing='support axes and sizes, panel pitch, underside and striping',planes=planes)
    a['posts']=[]
    for t in np.linspace(-43.48,43.48,12):
        h=probe(a,[[t,0]])[0]+a['H']
        a['posts'].append([round(t,5),round(h,5)])
    view('LSH','East lot · canopy','east',25,-30,2,0,6.8,42,66)
    view('DIN','Campus · west from the air','en',222,552,120,574,123,35,64)
def run():
    court();array();storefront()
    for t in detect(f,p,images,prior()):
        a=add('canopy estimate',t['id'],'en',*t['q'],0,'NJ2023 class 1 + NJ2025 RGB',[2*t['radius'],2*t['radius'],t['height']],'inferred','trunk axis, continued presence, species and spread')
        probe(a,[[0,0]])
    assert len(assets)==len(set(a['id'] for a in assets))
    write('contacts.csv',contacts)
    (out/'scene.json').write_text(json.dumps(dict(items=assets,views=views,surfaces=sorted(set(f.names))),allow_nan=False,indent=1))
    for a in assets[:24]:print(a['id'],a['support'],a['H'],a.get('feet',''),a.get('planes',''))
if __name__=='__main__':run()
