"""Local survey coordinates, clockwise exterior. Cuts below soffit are separate from roof extents."""
from controls import *
from scipy.spatial import cKDTree
def pieces(p):
 if p.geom_type=='Polygon':
  if p.area>.00001:yield sh.orient_polygons(p,exterior_cw=True)
 elif hasattr(p,'geoms'):
  for a in p.geoms:yield from pieces(a)
def rect(i,a,b,c,d):
 return Polygon([point(i,s,t) for s,t in [(a,c),(a,d),(b,d),(b,c)]])
A=Polygon([*v[19:30],*v[48:51],*v[109:113]])
B=Polygon(v[50:110])
tip=Polygon(v[92:103])
neck=Polygon([*v[89:93],v[102],v[103],(519.8,384.35),(524.36,383.8),(524.62,375.2)])
east1=Polygon(v[60:68]);east2=Polygon(v[75:87])
zones={'A':A,'Towers':Polygon([*v[112:],*v[:20]]),'East':Polygon(v[29:49]),'Quads':tip,'Link':neck,'E1':east1,'E2':east2,'B':B-sh.union_all([tip,neck,east1,east2])}
assert abs(sum(x.area for x in zones.values())-ring.area)<.001
assert sh.union_all(list(zones.values())).symmetric_difference(ring).area<.001
patch=dict(zip(zones,['R02','R03','R05','R04','R04','R07','R08','R01']))
high={k:level[patch[k]] for k in zones}
# R06 faceted crown, R09 smaller raised cap. R12 is hollow, with lower R02 returns inside.
crown=Polygon([v[123],v[124],v[125],v[126],v[127],(444.4,545.8),(453,546.7),(462.6,537.05),(463.6,527.7),(457.7,519.67)]) & zones['Towers']
def hull(k,t=.22):
 p=sh.MultiPoint(q[ids==k,:2])
 return p.minimum_rotated_rectangle.buffer(t,join_style=2)
extras={'R06':(crown,'R03'),'R09':(hull('R09',.12)&crown,'R06'),'R13':(hull('R13',.08),'R02')}
S=39.79
gt=cKDTree(g[:,:2])
def grade(p):
 d,i=gt.query(p,k=6)
 return float(np.average(g[i,2],weights=1/(.25+d*d)))
length=np.linalg.norm(np.roll(v,-1,axis=0)-v,axis=1)
def owner(i):
 return min(zones,key=lambda k:zones[k].boundary.distance(Point(point(i,length[i]/2))))
# Through clearance is a removable test behind the two signed mouths.
crossing=rect(109,41.8,59,-21,2)
pocket=rect(109,-1,11.2,-5,2)
cores={}
for key,p in zones.items():
 if key in ('E1','E2'):continue
 inset=dict(A=1.15,B=1.56,Towers=.27,Quads=.58,Link=.46,East=.32)[key]
 poly=p.buffer(-inset,join_style=2)
 if key=='A':poly=poly-crossing-pocket
 if key=='Towers':poly=poly-rect(113,-.1,7.5,-2.02,1)
 cores[key]=poly
# Add the lower lateral masses without an invented access slot into B
cores["B"]=(B-(neck|tip)).buffer(-1.56,join_style=2)|east1.buffer(-.27,join_style=2)|east2.buffer(-.27,join_style=2)
# Tie inset walls back into their neighbors so a construction joint cannot read as a shortcut.
for left,right,i,j in [('East','A',29,48),('Quads','Link',92,102),('Link','B',103,89),('B','A',50,109)]:
 d=unit(v[j]-v[i]);n=np.array([-d[1],d[0]])
 a,b=v[i]+1.9*d,v[j]-1.9*d
 for key in (left,right):
  cores[key]=(cores[key]|(Polygon([a-2.3*n,a+2.3*n,b+2.3*n,b-2.3*n])&zones[key])).buffer(0)
# Raw cell envelope favors the diagonal end strip crossing the internal height split.
for name,pts in {
 'R10':[(441.7,541.3),(440.8,540.1),(435.75,543.75),(446.65,558.75),(461.9,547.45),(460.25,545.1)],
 'R11':[(462.7,530.3),(463.05,528),(457,519.96),(447.3,519.2),(440.13,524.5),(438.7,533.9),(443.95,541.22),(444.3,545.2),(452.8,546)],
 'R19':[(455.6,541.65),(461.73,536.95),(462.22,531.14)],
 'R12':[point(109,s,t) for s,t in [(2.55,-3.22),(19.55,-3.22),(19.55,-13.25),(16.3,-15.65),(5.5,-15.65),(2.55,-13),(2.55,-3.22)]],
 'R14':[(522.25,415.45),(523.95,415.45),(527.02,413.21),(528.65,402.5),(524.1,401.82)],
 'R15':[(489,358.8),(487.45,356.7),(494.8,351.45),(498.9,352.05),(499.85,353.25)],
 'R16':[(514.7,459.66),(520.7,455.2),(521.8,447.3),(518.65,446.8)],
 'R17':[(541.9,477.1),(543.65,475.8),(546,478.8),(543.95,480.2),(541.9,477.1)],
 'R18':[(518.8,375.7),(520.32,374.5),(524.4,375.16),(524.06,379.47),(521.7,379.24)]}.items():
 par=dict(R10='R03',R11='R06',R19='R06',R12='R02',R14='R01',R15='R04',R16='R01',R17='R02',R18='R04')[name]
 mask={'R03':zones['Towers']-crown,'R06':crown,'R02':A,'R04':neck|tip,'R01':zones['B']}[par]
 p=sh.LineString(pts).buffer(.61 if name!='R12' else .43,join_style=2,cap_style=2)&mask
 if name=='R10':p|=sh.LineString([(462.15,543.3),(463.8,545.3),(467.86,545.85),(469,545.05),(465.26,540.15)]).buffer(.68,join_style=2)&mask
 if name=='R17':p=Polygon(pts).buffer(.27,join_style=2)&ring
 if name=='R19':p-=extras['R11'][0]
 extras[name]=p,par
# 1036–37. Keep bearing ends, cut only the clear midspan from the old link proxy.
cores['Link']=cores['Link']-rect(91,.18,8.76,-8,2)
# 1039 and 1042. Preserve the near corner panels from V01 and expose the back of the elbow.
cores['B']=cores['B']-rect(106,12.45,26.9,-20,.05)
# Return the southern entrance backing toward the link. Do not assign a floor number.
cores['Link']=cores['Link']-rect(103,-.18,4.12,-2.02,.2)
cores['B']=max(pieces(cores['B']),key=lambda x:x.area)
cores['Link']=max(pieces(cores['Link']),key=lambda x:x.area)
cores['Link']=(cores['Link'] | (rect(103,.05,4.0,-5.5,-1.98)&neck)) - rect(103,0,4.05,-1.98,0)
cores['Towers']-=rect(114,-.1,8.8,-2.16,.2)
# Corner soffit wraps onto the signed face.
cores['Towers']-=rect(115,-.75,4.34,-2.07,1)
