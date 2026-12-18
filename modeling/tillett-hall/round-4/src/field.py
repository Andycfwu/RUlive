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
def coverage():
    old=rows('../round-3/coverage.csv')
    lengths=np.linalg.norm(np.diff(V,axis=0),axis=1)
    O='observed';E='estimated';X='unknown'
    runs={4:[(8.2,O),(lengths[4],E)],7:[(6.4,E),(lengths[7],X)],8:[(6.07,X),(lengths[8],O)],
        9:[(lengths[9],O)],12:[(9.4,O),(lengths[12],X)],23:[(20.8,X),(lengths[23],O)],
        25:[(lengths[25],O)]}
    new=[r for r in old if r['level']=='Ground' or int(r['face'][1:]) not in runs]
    for i,runs in runs.items():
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
        totals['round'+str(3+n)]=acc
        ax.text(41,53,'ROUND '+str(3+n),weight='bold',fontsize=13,color=ink)
        for k,(key,val) in enumerate(acc.items()):ax.text(36,46-k*5,'%.2f m    %s'%(val,key),fontsize=11,color=palette[key])
    fig.text(.07,.067,'Upper levels only. The Ground rows in coverage.csv retain the earlier baseline. New ground elements are in new-contacts.csv.',fontsize=11,color=ink)
    fig.savefig('previews/Coverage.png',dpi=145)
    Path('coverage.json').write_text(json.dumps(totals,indent=2))
if __name__=='__main__':coverage()
