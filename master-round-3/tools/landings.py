"""Local approach finishes on Round 2. Keep the terrain and the existing path surfaces intact."""
from read_mesh import *
def g():
    for name,m,t in load('../master-round-2/assets/RuLive-Master.glb',lambda n:n.startswith(('Terrain /','Paths /','Streets /','Facade B / Passage floor'))):
        mask=((t.min(1)<[16,63,38]) & (t.max(1)>[-40,4,33])).all(1)
        for tri in t[mask]:
            poly=Polygon(tri[:,:2])
            if poly.area>1e-7: yield name,poly,np.linalg.solve(np.c_[tri[:,:2],np.ones(3)],tri[:,2])
site=list(g())
tree=sh.STRtree([p for _,p,_ in site])
def grade(u,v):
    return max((site[i][2] @ [u,v,1],site[i][0]) for i in tree.query(sh.Point(u,v),predicate="intersects"))[0]
def outer(u):
    x=u-1.624255
    return 54.659341+x*(.026298/47.119004 if x<0 else .043447/23.734382)
def inner(u):return 39.206113-(u+19.327549)*.001749
def pos(u,d,h,ext):
    v=d if ext=="link" else outer(u)+d if ext else inner(u)-d
    return [65+u*c+v*s,h-35,4+u*s-v*c]
patches=[]
def grid(title,u0,u1,ds,calc,ext=True):
    us=np.linspace(u0,u1,1+math.ceil((u1-u0)/.16))
    points=[];idx=[]
    n=len(us)
    for j,d in enumerate(ds):
        for i,u in enumerate(us):
            k=len(points)
            points.append(pos(u,d,calc(u,d),ext))
            if i*j:idx.extend([k-n-1,k-n,k,k-n-1,k,k-1] if ext else [k-n-1,k,k-n,k-n-1,k-1,k])
    # Project perimeter down to make a solid edge wherever the old lawn falls away.
    ring=[*range(n-1),*range(n-1,len(points)-1,n),*range(len(points)-1,len(points)-n,-1),*range(len(points)-n,0,-n)]
    if not ext:ring.reverse()
    for i,b in enumerate(ring):
        a=ring[i-1]
        p,q=points[a],points[b];k=len(points)
        points.extend([p,[p[0],p[1]-.19,p[2]],[q[0],q[1]-.19,q[2]],q])
        idx.extend([k,k+1,k+2,k,k+2,k+3])
    patches.append(dict(name='Paths / B '+title,p=points,i=idx))
# Existing parking walk starts 5.65 m from the wall. Follow it through the
# last strip. The return against each service panel is a separate finish.
def basewalk(u,d):
    base=grade(u,outer(u)+d)
    if d<1.66:return max(base+.019,35.022-.008*d)
    meet=grade(u,outer(u)+5.79)+.006
    return max(base+.005,np.interp(d,[1.66,4.9,5.79],[35.008,35.008,meet]))
def px(p):return -17.9-(p-1944)/(60.8+.00255*(p-1944))
intervals=[(px(r),px(l))for l,r in [(333,394),(1175,1278),(1330,1432),(1612,1690),(2681,2818),(2866,3004)]]
sills=[round(float(max(basewalk(k,d) for k in np.linspace(l-.18,r+.18,36) for d in [0,.13])+.008),4)for l,r in intervals]
def park(u,d):
    h=basewalk(u,d)
    for (l,r),sill in zip(intervals,sills):
        fade=max(0.,min(1.,(1.66-d)/1.4,(u-l+.8)/.62,(r+.8-u)/.62))
        h=max(h,h+(sill-.008-h)*fade)
    return h
def court(u,d):
    end=grade(u,inner(u)-2.65)
    return max(grade(u,inner(u)-d)+.005,np.interp(d,[0,.22,2.65],[35.084,35.08,end+.005]))
grid('parking approach',-21.24,-14.56,[0,.136,.36,.65,.85,1.2,1.66,2.4,3.2,4,4.9,5.42,5.64,5.70,5.79],park)
grid('courtyard landing',-21.23,-17.37,[0,.08,.14,.2,.22,.4,1.1,1.83,2.65],court,False)
for title,l,r in [('west walk',-35.62,-21.24),('east walk',-14.56,11.18)]:
    grid(title,l,r,[0,.13,.36,.65,.84,1.02,1.4,1.66],park)
def route(u,d):
    h=np.interp(d,[6.075,9.93,10.75],[grade(u,6.075)+.005,grade(u,9.93)+.007,grade(u,10.75)+.005])
    return max(h,grade(u,d)+.004)
grid('street link',-22.342,-15.938,[6.075,6.1,7,8,9,9.65,9.78,9.93,9.96,10.25,10.75],route,"link")
Path('build/paths.json').write_text(json.dumps(patches))
Path('rear/service.json').write_text(json.dumps(sills)+'\n')
print('Fitted lower edges',sills)
