from site4146 import *
import pyproj
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.patches import Polygon as Poly
from matplotlib.lines import Line2D
from matplotlib import patheffects as pe
offset=np.array([155385,187395])
verts=V-offset
ink='#163447';orange='#be5022';blue='#4264a1';teal='#007169';grey='#8d9ba0';paper='#fbfaf6'
def polys(file,ids=None):
    data=json.loads(Path(file).read_text())
    epsg=data['spatialReference']['latestWkid']
    pyproj.datadir.append_data_dir(str(Path('../../../phase-1a/cache').resolve()))
    t=pyproj.Transformer.from_crs(epsg,6526,always_xy=True)
    for feat in data['features']:
        if ids and feat['attributes']['BldgNum'] not in ids:continue
        g=sh.Polygon()
        for ring in feat['geometry']['rings']:
            pts=np.asarray(ring)[:,:2]
            geom=sh.Polygon(np.column_stack(t.transform(*pts.T))-offset)
            if geom.intersects(sh.box(-30,-35,160,143)):g=g.symmetric_difference(geom.buffer(0))
        if not g.is_empty:yield g
walk=sh.union_all(list(polys(packet.parent/'field/walk.json'))).buffer(0)
def overview(ax):
    for geom,color in [(walk,'#cddfd7'),*[(x,'#dddcd6') for x in polys('../../../phase-1a/sources/LIV.json',[4147,4153,4152])]]:
        for poly in sh.get_parts(geom):
            ax.fill(*poly.exterior.xy,color=color)
            for ring in poly.interiors:ax.fill(*ring.xy,color=paper)
    ax.fill(*verts.T,color=ink)
    ax.set(xlim=(-28,147),ylim=(-34,134),aspect='equal')
# Camera positions snapped to the local Rutgers walkway polygons. Access is unverified.
from shapely.ops import nearest_points
def aim(i,t):return verts[i]+t*(verts[i+1]-verts[i])
groups=[
('1A',(107,21),verts[10],'NW','SE step','F009–011','Ground to roof. Both back corners, complete soffit, post feet, paving and rear wall.'),
('1B',(113,61),verts[9],'SW','SE reverse','F008–010','Reverse from the other circle approach. Keep the leading corner and the back wall in one scan.'),
('2A',(17,-19),aim(19,.5),'NE','Parking side','F019','Both limits of overhead strip and wall below. Tilt up from grade to roof.'),
('2B',(75,-7),aim(19,.1),'NW','Parking return','F016–022','Sight along strip toward v20. Hold platform, doors, post bases and level changes.'),
('3A',(10,80),aim(23,.59),'SE','Carr side','F023–024','Track portico, plaque, rail and grid to v24. Keep upper wall.'),
('3B',(31,98),aim(25,.16),'SSE','Portico reverse','F024–025','Look into v25 and reverse along colonnade. Tie posts, 53, landing and low band.'),
('4A',(61,104),aim(26,.27),'SW','Towers walk','F025–026','Both hedge ends, cap feet, all tiers and panel at corner.'),
('4B',(85,81),aim(0,.76),'WSW','Large circle','F000–007','Return to v0 then sweep SW to v7. Include all levels.'),
('5A',(110,4),aim(12,.96),'WNW','Stepped end','F011–016','Turn along east path. Include each change of plane, parapet and grade.'),
('5B',(-4,40),aim(22,.52),'ENE','West return','F020–023','Look along facade to loading, then back to v23. Capture upper bays and grade.')]
def field():
    f=plt.figure(figsize=(15,10),facecolor=paper)
    ax=f.add_axes([.03,.105,.585,.77],facecolor=paper)
    overview(ax);ax.axis('off')
    f.text(.06,.926,'Tillett Hall   /   field sequence',color=ink,weight='bold',fontsize=24)
    f.text(.06,.884,'4146     •     53 Avenue E     /     Start at the smaller Lucy Stone circle. Keep both ends of each wall in overlapping views.',color=ink,fontsize=12)
    ax.text(47,49,'TILLETT\n4146',ha='center',weight='bold',color='white',fontsize=17)
    for x,y,s in [(1,105,'CARR'),(77,122,'TOWERS'),(126,81,'LUCY\nSTONE'),(7,6,'PARKING')]:ax.text(x,y,s,ha='center',color=ink,fontsize=10,weight='bold')
    for k,(dx,dy) in {0:(-4,-4),1:(-4,1),7:(-3,-4),9:(-5,2),10:(-4,-1),12:(-5,-1),15:(-2,5),19:(-2,4),20:(0,4),23:(6,0),24:(1,-5),25:(-1,-5),26:(0,-5)}.items():
        ax.text(*(verts[k]+[dx,dy]),'v'+str(k),ha='center',va='center',fontsize=8,color='white')
    ax.plot([-20,0],[-27,-27],color=ink,lw=2.5)
    ax.text(-10,-24,'20 m',ha='center',color=ink)
    ax.annotate('N',xy=(-17,127),xytext=(-17,116),color=ink,weight='bold',ha='center',arrowprops=dict(arrowstyle='-|>',color=ink))
    output=[]
    for i,(code,pt,tgt,orient,label,face,body) in enumerate(groups):
        col=[orange,orange,'#8a5010','#8a5010',teal,teal,blue,blue,'#555268','#555268'][i]
        eye=np.array(nearest_points(walk,sh.Point(pt))[0].coords[0])
        vec=tgt-eye
        compass=np.degrees(np.arctan2(*vec))%360
        output.append([code,face,*(eye+offset).round(2),*(tgt+offset).round(2),orient,round(compass,1),body])
        ax.annotate('',xy=tgt,xytext=eye,arrowprops=dict(arrowstyle='-|>',color=col,lw=2.7,mutation_scale=15))
        ax.text(*eye,code,color='white',ha='center',va='center',weight='bold',fontsize=10,bbox=dict(boxstyle='circle,pad=.42',fc=col,ec=paper,lw=1.4))
        y=.811-i*.074
        f.text(.635,y,code+'    '+label+'    /    '+orient,color=col,weight='bold',fontsize=12)
        import textwrap
        f.text(.635,y-.018,'\n'.join(textwrap.wrap(face+'   '+body,62)),fontsize=9.8,color=ink,va='top')
    f.text(.06,.046,'Rutgers GIS    •    Pale green shows mapped walks. Use the nearest accessible public position. Camera points are approximate, not surveyed.',color=ink,fontsize=10)
    f.savefig('views/Field.png',dpi=145)
    with open('cameras-field.csv','w') as h:
        w=csv.writer(h);w.writerow('priority face camera_E camera_N target_E target_N direction grid_bearing framing'.split());w.writerows(output)
def coverage():
    old=rows('../round-2/coverage.csv')
    new=[r for r in old if r['level']=='Ground' or r['face'] not in ['F024','F025','F026']]
    lengths=np.linalg.norm(np.diff(V,axis=0),axis=1)
    for i,runs in [(24,[(1.8,'estimated'),(lengths[24],'observed')]),(25,[(.35,'unknown'),(lengths[25],'observed')]),(26,[(lengths[26],'observed')])]:
        start=0
        for end,kind in runs:
            new.append(dict(zip(old[0].keys(),['Upper',f'F{i:03}',start,end,end-start,kind])))
            start=end
    for run in [old,new]:
        for r in run:
            j=int(r['face'][1:]);last=lengths[j]
            a,b=map(float,[r['station_from_m'],r['station_to_m']])
            b=last if abs(b-last)<.0001 else b
            r['station_to_m']=b;r['length_m']=b-a
    with open('coverage.csv','w') as h:
        w=csv.DictWriter(h,fieldnames=old[0].keys());w.writeheader();w.writerows(new)
    fig=plt.figure(figsize=(14,8),facecolor=paper)
    fig.text(.066,.925,'Upper pattern   /   334.67 m around Tillett',fontsize=22,color=ink,weight='bold')
    fig.text(.066,.87,'North up   •   The same 27 edges in both rounds. Color shows evidence for a pattern on part of a tier, never a verified count at every floor.',color=ink,fontsize=11)
    palette={'observed':teal,'estimated':orange,'unknown':grey}
    totals={}
    for n,run in enumerate([old,new]):
        ax=fig.add_axes([.04+n*.48,.15,.435,.63])
        ax.set(xlim=(-10,115),ylim=(-9,104),aspect='equal');ax.axis('off')
        ax.fill(*verts.T,color='#e5ebe8');acc=dict.fromkeys(palette,0.)
        for r in run:
            if r['level']!='Upper':continue
            j=int(r['face'][1:]);l=lengths[j];s=np.array([r['station_from_m'],r['station_to_m']],float)
            line=verts[j]+np.outer(s/l,verts[j+1]-verts[j])
            ax.plot(*line.T,color=palette[r['evidence']],lw=7,solid_capstyle='butt')
            acc[r['evidence']]+=r['length_m']
        ax.scatter(*verts.T,s=8,color=paper,zorder=4)
        for j,loc in [(0,(66,80)),(7,(90,61)),(10,(103,37)),(19,(44,8)),(23,(3,81)),(24,(28,95)),(25,(41,101)),(26,(64,97))]:
            ax.annotate('F%03d'%j,(verts[j]+verts[j+1])/2,loc,fontsize=9,ha='center',color=ink,arrowprops=dict(arrowstyle='-',lw=.8,color=ink))
        assert abs(sum(acc.values())-lengths.sum())<1e-6
        totals['round'+str(2+n)]=acc
        ax.text(41,53,'ROUND '+str(2+n),weight='bold',fontsize=13,color=ink)
        for k,(key,val) in enumerate(acc.items()):ax.text(36,46-k*5,'%.2f m    %s'%(val,key),fontsize=11,color=palette[key])
    fig.text(.07,.067,'F024 faces NE. F025 faces NW. F000–023 stay unresolved. Ground, soffit and roof observations do not earn upper coverage.',fontsize=11,color=ink)
    fig.savefig('views/Coverage.png',dpi=145)
    Path('coverage.json').write_text(json.dumps(totals,indent=2))
if __name__=='__main__':field();coverage()
