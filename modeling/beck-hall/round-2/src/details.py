"""Exported geometry tests independent of the construction steps."""
from contact import *
from collections import defaultdict
def collect(path):
    parts=defaultdict(dict)
    for name,mat,t in read(path,lambda n:True):
        parts[name[9:]][mat[9:]]=t
    return parts
old,now,alt=[collect(f) for f in [ROOT.parent/'round-1/model.glb',ROOT/'model.glb',ROOT/'previews/NotchStudy.glb']]
def same(a,b,k):
    return a[k].keys()==b[k].keys() and all(np.array_equal(t,b[k][m]) for m,t in a[k].items())
retained=sorted(k for k in old.keys() & now.keys() if same(old,now,k))
print('Identical named triangle arrays by material',len(retained),retained)
assert set('R01 R02 R03 Fascia Address Name016 Name019 LandingNE SurveyHold008 SurveyHold010 RoofProfiles'.split())<=set(retained)
assert all(same(now,alt,k) for k in now.keys()&alt.keys())
assert now.keys()-alt.keys()=={'F009Unresolved'}
assert alt.keys()-now.keys()=={'LandingSE','F009TrialSurround','F009TrialSill','F009TrialLeaves'}
assert all('Notch' not in k and 'Trial' not in k and k!='LandingSE' for k in now)
print('Trial swaps',now.keys()-alt.keys(),sorted(alt.keys()-now.keys()))
def local(t,i):
    w=edge(i)
    a=t[:,:,:2]-w.p
    return np.stack((a@w.x,t[:,:,2],a@w.d),axis=-1)
for variant,asset in [('default',now),('trial',alt)]:
    for i,keys in [(8,['SurveyHold008']),(9,[k for k in asset if k.startswith('F009')]),(10,['SurveyHold010'])]:
        # Orthographic projection. Test return and back planes without the trim,
        # then include only the recessed liner in the trial aperture.
        w=edge(i)
        ts=np.concatenate([local(t,i) for k in keys for m,t in asset[k].items() if m in ('Brick','Skirt','Liner')])
        area=[Polygon(q[:,:2]) for q in ts]
        total=sh.union_all(area)
        loss=(box(0,32.27,w.l,SE)-total).area
        double=sum(q.area for q in area)-total.area
        print(variant,i,'projected gap and double area m2',loss,double)
        assert loss<.0006 and double<.0006
        if i!=9 or variant=='default':assert np.max(abs(ts[:,:,2]))<.00003
        for x in [0,w.l]:
            for z in [32.27,SE]:
                assert np.min(np.linalg.norm(ts-[x,z,0],axis=2))<.00003
    if 'LandingSE' in asset:
        seat=local(asset['LandingSE']['Stone'],9)
        shoe=local(asset['F009TrialSill']['Pull'],9)
        assert abs(seat[:,:,1].max()-shoe[:,:,1].min())<.00001
        assert seat[:,:,0].min()<shoe[:,:,0].min()<shoe[:,:,0].max()<seat[:,:,0].max()

def plane(a):
    h=37.895
    stone=local(a['LandingNE']['Stone'],0)
    top=sh.union_all([Polygon(q[:,[0,2]]) for q in stone if abs(q[:,1]-h).max()<1e-5])
    pieces=[]
    for name in ['ForkBank','ForkSill']:
        for t in a.get(name,{}).values():
            for q in local(t,0):
                if abs(q[:,1]-h).max()<1e-5 and np.cross(q[1]-q[0],q[2]-q[0])[1]>0:
                    pieces.append(Polygon(q[:,[0,2]]))
    return (sh.union_all(pieces)&top).area
print('NE seat common upward area m2',plane(old),plane(now))
assert 1.55<plane(old)<1.56 and plane(now)<1e-7
for i,name in [(0,'ForkSill'),(9,'F009TrialSill')]:
    t=local(alt[name]['Pull'],i)
    print(name,'H',t[:,:,1].min(),t[:,:,1].max())
    assert abs(np.ptp(t[:,:,1])-.013)<1e-5
assert len(now['ForkBank']['DoorPane'])==2*(6*2+4*2+3)
print('NE 6 leaves with two lights, 4 side modules, 3 transoms')
field=local(now['FieldPanels']['Vision'],14)
blinds=local(now['FieldBlinds']['Shade'],14)
assert len(field)==180 and len(now['FieldVents']['Joint'])==360
for a in [old,now]:
    g=np.concatenate([local(t,14) for m,t in a['FieldPanels'].items() if m in ('Glass','BlueGlass','Frit','Vision')])
    shade=local(a['FieldPanels' if a is old else 'FieldBlinds']['Shade'],14)
    print('F014 pane range and nearest shade clearance',g[:,:,2].min(),g[:,:,2].max(),g[:,:,2].min()-shade[:,:,2].max())
assert field[:,:,2].min()-blinds[:,:,2].max()>.0509
print('F014 count',len(field)//6,'pitch',edge(14).l/30,'vent positions',30)
schedule=[]
for idx in range(6,1,-1):
    w=edge(idx)
    panes=local(now['LawnSlots']['Vision'],idx)
    # Split on face membership and group the three lights at a common station.
    p=panes[(abs(panes[:,:,2]+.448).max(1)<.00004)&(panes[:,:,0].min(1)>0)&(panes[:,:,0].max(1)<w.l)]
    for s in sorted(set(p.reshape(-1,2,3,3)[:,:,:,0].mean((1,2)).round(3))) if len(p) else []:
        # Recover bottom of projecting sill from the exported front edge.
        stones=local(now['LawnSlots']['Stone'],idx)
        q=stones[(abs(stones[:,:,2]-.044).max(1)<.00005)&(abs(stones[:,:,0].mean(1)-s)<.5)]
        assert len(q)==2
        st=w.l-s
        ref=min([r for r in obs if int(r['v1'])==idx],key=lambda r:abs(float(r['along_m'])-st))
        z=q[:,:,1].min()
        schedule.append([idx,round(st,3),*grid(w.pos(s)).round(4),round(z,4),ref['along_m'],ref['near_H'],round(z-float(ref['near_H']),4)])
    if len(p):
        shade=local(now['LawnSlots']['Shade'],idx)
        d=shade[(abs(shade[:,:,2]+.465).max(1)<.00004)&(shade[:,:,0].min(1)>0)&(shade[:,:,0].max(1)<w.l)]
        if len(d):assert p[:,:,2].min()-d[:,:,2].max()>.0169
print('F002–006',len(schedule),'stacks, lower stone minus nearest window medians', [r[-1] for r in schedule])
assert len(schedule)==8
table('slots.csv','edge from_first_vertex_m E N stone_bottom_H near_station median_H delta_m',schedule)
# Test every NE slot head and cap against the matching mapped wall axis.
for i,station,*_ in schedule:
    w=edge(i)
    center=w.l-station
    for material,d in [('Panel',.381),('Cap',.409)]:
        q=local(now['LawnSlots'][material],i)
        ids=(np.abs(q[:,:,2]-d).max(1)<3e-5)&(np.abs(q[:,:,0].mean(1)-center)<.4)
        assert ids.sum()==2
print('All 8 heads at +381 mm and caps at +409 mm')
assert np.array_equal(old['LawnSlots']['Panel'],now['LawnSlots']['Panel'])
assert np.array_equal(old['LawnSlots']['Stone'],now['LawnSlots']['Stone'])
report=json.loads((ROOT/'overlaps.json').read_text())['4145']
assert not report['broad_overlaps'] and not report['register']['missing_ids'] and not report['register']['different_paths']
print('All registered paths and broad overlap test passed')
