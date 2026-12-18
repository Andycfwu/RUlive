from pathlib import Path
import numpy as np, csv,json
R=Path(__file__).resolve().parents[1]
ROOT=R.parents[2]
P=ROOT/'research/livingston/4181/measurements'
def rows(f):
    with f.open() as stream:return list(csv.DictReader(stream))
ring=np.loadtxt(P/'footprint.csv',delimiter=',',skiprows=1,usecols=[2,3])[:-1]
O=ring[2]
vx=(ring[1]-O)/np.linalg.norm(ring[1]-O)
A=np.array([vx,[-vx[1],vx[0]]])
def xy(q):return (np.array(q)-O)@A.T
def en(q):return np.array(q)@A+O
def world(q):
    p=np.array(q,float)
    w=en(p[...,:2])
    return np.stack([w[...,0]-155235,p[...,2]-35,187849-w[...,1]],axis=-1)
def invert(q):
    p=np.array(q,float)
    w=xy(np.stack([155235+p[...,0],187849-p[...,2]],axis=-1))
    return np.stack([w[...,0],w[...,1],p[...,1]+35],axis=-1)
bounds=xy(ring)
W,D,K,L=bounds[1,0],bounds[0,1],bounds[7,0],bounds[4,1]
cells=rows(P/'surface_cells.csv')
def samples(test):
    pts=np.array([[float(r[k]) for k in ('E','N','H_NAVD88')] for r in cells if test(r)])
    pts[:,:2]=xy(pts[:,:2])
    return pts
g=samples(lambda r:r['class']=='2')

# Model space in metres. X grows SE from v2, Y grows NE, z is NAVD88.
SOFFIT=54.94
ROOF=61.743
RIM=62.13
MAIN=45.0
END=59.35
TIP=79.35
NOTCH=40.66
ENTRY=36.845
# Reserved road rectangle is deliberately wider than the lane proxy.
ROAD=(40.5,52.,-6.,26.)
def road(y):
    return float(np.interp(y,[-10,-3,2,21,26,45,75,100],[35.66,35.80,35.87,36.09,36.12,36.42,36.82,36.86]))
def grade(x,y):
    # Private display only. Interpolate outside the occluded zone.
    if ROAD[0]<=x<=ROAD[1] and -10<=y<=26:return road(y)
    if 0<=x<ROAD[0] and 1<=y<=45:
        return float(np.interp(y,[1,12,24,37,45],[36.12,36.29,36.50,36.70,36.82])-.09*max(0,(x-26)/8))
    if ROAD[1]<x<=84 and 0<=y<=22:return 36.025+.003*y
    delta=(g[:,0]-x)**2+(g[:,1]-y)**2
    i=np.argpartition(delta,8)[:8]
    return float(np.average(g[i,2],weights=1/(delta[i]+.20)))
# Foot -> head, separate approximate members, never derive clearance from member length.
# Local estimates from D05 and D08, symbol direction interpreted against C401, C405 and C432.
legs=[
 (3.38,16.78,1.58,15.78),(8.04,6.86,6.48,5.68),
 (12.62,9.87,15.88,10.31),(16.80,2.54,19.66,1.55),
 (21.33,17.73,17.71,19.01),(27.28,18.13,29.34,18.88),
 (32.43,10.16,33.02,11.89),(34.64,3.66,39.62,1.52),
 (53.55,18.61,52.56,18.80),(53.46,8.22,55.16,10.18)]
# pair centers, tangent (plan), clear leaf-group width, modeled seat, outward normal
doors=[('Lobby_W',17.96,45.35,1,0,2.12,ENTRY),('Lobby_E',22.64,45.35,1,0,2.12,ENTRY),
       ('End_SW',TIP,15.1,0,1,1.24,36.125),('End_NE',TIP,18.85,0,1,1.24,36.125)]
# Infer individual roof planes using all samples from each named patch.
def roof_forms():
    forms={}
    for k in range(3,10):
        rid=f'R{k:02d}'
        q=samples(lambda r:r['patch']==rid)
        axis=0 if k>=8 else 1
        center=np.median(q[:,axis])
        a,b,c=np.linalg.lstsq(np.c_[q[:,:2],np.ones(len(q))],q[:,2],rcond=None)[0]
        if axis==0:lim=[center-2.18,center+5.42,1.78,16.0]
        else:lim=[7.5,23.07,center-(1.96 if k==7 else 2.20),center+5.58]
        forms[rid]=[lim,[a,b,c],len(q)]
    return forms
def table(filename,header,values):
    with (R/filename).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(values)
def position(x,y,z):
    return [round(a,5) for a in [x,y,*en((x,y)),z]]
if __name__=='__main__':
    table('supports.csv','id foot_X foot_Y foot_E foot_N seat_H head_X head_Y head_E head_N underside_H length_m basis confidence',
    [[f'S{i:02}',*position(x,y,grade(x,y)),*position(u,v,SOFFIT),round(np.linalg.norm([u-x,v-y,SOFFIT-grade(x,y)]),3),'C401 C405 C432 V01 V02 D05 D08 placement estimate','low'] for i,(x,y,u,v) in enumerate(legs,1)])
    table('contacts.csv','group point X Y E N H basis confidence',
      [[key,j,*position(x+dx*t+dy*d,y+dy*t-dx*d,h+dh),'C431 C410 D05 nearby grade only','low']
       for key,x,y,dx,dy,w,h in doors for j,t,d,dh in [('sill',0,0,0),('left',-w/2,0,0),('right',w/2,0,0),('landing',0,1.2,-.018)]])
    table('road.csv','Y X_low X_high low_E low_N high_E high_N proxy_H observation',
          [[y,*ROAD[:2],*np.round(en((ROAD[0],y)),4),*np.round(en((ROAD[1],y)),4),round(road(y),4),'estimated under span' if 0<=y<=D else 'approach interpolation'] for y in range(-6,27)])
    (R/'roof.json').write_text(json.dumps(roof_forms(),indent=2)+'\n')

# R02 estimates, not the published R02 text source. Flat shoulders with transition.
trim_profile=[(24.,62.913),(24.85,62.913),(25.86,62.58),(26.57,62.58)]
