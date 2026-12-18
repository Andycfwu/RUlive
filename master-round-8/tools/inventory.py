"""Regenerate the zone inventory from final geometry, not counts in handoffs."""
from site8 import *
from verify import check
from pyproj import Transformer
# Sources are leads for the zone. A photo's camera position is not the subject position.
gaps=[
('0990–1006','A shade stair at Henry’s','Sidewalk at the diner end of the freestanding stairs','NE along the row of red umbrellas from the top step, then SW along the rail','height of both landings, paving fall past the round lid, table offsets from the tree line and rail feet'),
('1007–1012','B rear path and D','Public walk at the parking end of B','SE along the path, then toward the separate utility facade in 1009','gap in path coverage, fixtures at D and parking stops'),
('1007–1014','B to C garden deck','B end beside the diagonal deck','SE along the rail, reverse from C','deck end levels, tree wells, edging and drain endpoints'),
('1013–1020','C ground passages','Street edge of 95 Joyce Kilmer','NE into courtyard, then NW along the garden link','two cover offsets, passage slopes, crossing endpoints and parking curb'),
('NJ2023 + NJ2025','East parking array','Public path beside row centred E155546 N187670','NE at ground level along the row and across the first bay','actual post pitch, curb, markings and location of accessible spaces'),
('0983–0989','Business School span','Roundabout sidewalk at the start of the tilted supports','NE toward the crossing and back SW','curb faces, S08/S09 feet, warnings and banner offsets'),
('0974–0982 + Beck and Beck NE scans','Beck northwest approach','Upper path at Business School stair','NE down steps and NW along return','measured drop to lower sill, rail feet and wall ends'),
('0955 + 0961–0966','Amphitheater and Green','Path at lowest seating tier','across tiers toward the center, then along the outer arc','tier end transitions, drainage, low lights and bollard count'),
('0947–0960 + LSC 4 scan','Student Center and Dining link','NW end of covered crossing','SE along both edges, return NW','post feet, lateral gaps, drain, wall joints and measured underside clearance'),
('0967–0973 + 1021–1022','Club court and Dining forecourt','Midpoint between the two outer Club benches','SE toward doors, then outward along the coping. From the curved planter in 0970 face SW toward the main Dining doors','curve ends and level tie to brick, station of lantern and grate on the separate main walk'),
('NJ2023 + NJ2025','Southwest field margin','Public paved edge of the southwest lawn','parallel to the field edge toward Beck','verify gates, fences, path terminations and field lights before modeling'),
('1023–1027 + Carr entrance scan','Carr southwest corner','Low paved spur below Carr','NE at the wall, follow southeast walk uphill','retaining edge, any lower opening, bank height and deck transition'),
('1028–1035 + TowerAngle','Tillett recessed frontage','Top of the steps in 1033','SE along the glass and back from the far flight','two step profiles, planter rim, N3 grade and actual column foot levels'),
('1034–1047 + owner identification','Lucy Stone branches','Large circle at the five tables','NE along brick toward A-Wing, return and take E/SE branch','branch registration, route to the B-Wing door, sill ties and table spacing'),
('1036–1038 + NJ2025','Quads edge and south parking','Public Quads fork by the planted island','NW through link then SE on return','path edges, red box, low brick returns, verify later parking roof date')]
priorities=[2,2,2,1,2,1,1,2,1,2,3,1,1,1,2]
def requests():
    requests=[]
    for i,(refs,where,camera,face,gap) in enumerate(gaps):
        z='%02d'%(i+1)
        requests.append(dict(id='LIV-'+z,zone=z,priority=priorities[i],location=where,camera=camera,direction=face,missing=gap,existing=refs))
    write('requests.csv',requests)
    lines=['# Livingston · outdoor evidence still needed','',
           'These ground-level checks consolidate the existing field lists. Start with P1. P2 is useful if passing. P3 can wait for a better plan or public view. Confirm unknowns from existing material first. A complete, measured profile is more useful than extra front portraits. Use exterior public paths and keep people, windows into occupied rooms and license plates out of frame.',
           '', 'The patio layout, five umbrella tables, utility building D identity and Beck stair direction are settled. Skip repeat photos of those. The patio drop still needs a measurement. Do not rescan the occupied space.','']
    for r in sorted(requests,key=lambda t:t['priority']):
        lines.extend([f"### P{r['priority']} · {r['id']} · {r['location']}",'',f"Stand at {r['camera'][0].lower()+r['camera'][1:]}. Aim {r['direction']}. Check {r['missing']}. Existing evidence includes {r['existing']}.",''])
    lines.extend(['### P2 · More precise ties if already on site','',
      '- **A · Qdoba return, ground floor.** From the outboard end of the rack in 1004, face SW along the loops. Include both column bases, rack ends and adjacent seats. From the shop side look SW through the low wall opening to document its back edge and cover. A single known-length reference will settle scale.',
      '- **4160 · Rutgers Zone, ground floor.** Only if unoccupied, aim down from the outside corner shown in 0958 toward the lower court. Measure one flight from lower paving to upper landing. The six visible tread edges and two doors already have photos.',
      '- **Beck · 99 Avenue E, ground floor.** From the centre of the apron in 0976, face SW across the two pots to the signed wall. An offset to a paving joint or a measured pot diameter would refine the scan fit. Skip another general portrait.','',
      'Keep unresolved building questions on the [earlier field list](../master-round-6/field-2026-12-17/PHOTOS_NEEDED.md), including Beck F009 and Tillett F019. For isolated utilities, signs, transit and drains without a site tie, check plans and existing images before scheduling a field trip.'])
    (base/'PHOTOS_NEEDED.md').write_text('\n'.join(lines))
    return {r['zone']:r for r in requests}

def audit_grid(f):
    # A systematic 2 m screen, using actual class 2 points only. Never compare a nearest-fill DEM.
    i,j=np.mgrid[3:1319:4,3:1319:4];g=np.load(work/'height.npz')['observed'][i,j].ravel()
    q=np.c_[j.ravel()*.5-54.75,974.75-i.ravel()*.5]
    h,n=f.query(q);valid=np.isfinite(h);survey=np.isfinite(g)
    buildings=sh.union_all(list(sv.polys.values()))
    inside=sh.contains_xy(buildings,q[:,0]+155000,q[:,1]+187000)
    data=[];tiles=defaultdict(list)
    outliers=[]
    for j in np.flatnonzero(valid&survey&~inside&(np.abs(h-g)>.25)):
        x,y=q[j]
        outliers.append(dict(zone=zone(x,y),E=x+155000,N=y+187000,mesh=n[j],model_H=round(h[j],4),min_class2_H=round(float(g[j]),4),difference_m=round(h[j]-g[j],4)))
    # A single point beside a bank, wall or deck is a poor target for regrading.
    # Summarize both sides of the neighbourhood rather than discarding the low returns.
    cloud=np.load(work/'cloud.npy',mmap_mode='r')
    ground=cloud[cloud[:,3]==2,:3]
    tree=cKDTree(ground[:,:2])
    for row in outliers:
        pt=xy(row)
        nearby=ground[tree.query_ball_point(pt,2),2]
        lo,med,hi=np.percentile(nearby,[10,50,90])
        why=('raised deck' if row['mesh']=='Bridge / Garden deck'
             else 'large local range' if hi-lo>.6
             else 'sparse' if len(nearby)<15
             else 'persistent difference' if abs(row['model_H']-med)>.25
             else 'check local detail')
        row.update(nearby=len(nearby),p10=round(lo,3),median=round(med,3),p90=round(hi,3),review=why)
    write('ground-screen.csv',outliers)
    for j,(x,y) in enumerate(q):
        z=zone(x,y);tiles[z,int((x+55)//25),int((975-y)//25)].append(j)
    for (z,i,j),ids in sorted(tiles.items()):
        if not any(valid[ids]):continue
        ids=np.array(ids)
        s=ids[valid[ids]&survey[ids]&~inside[ids]]
        d=h[s]-g[s]
        data.append(dict(zone=z,west=154945+i*25,north=187975-j*25,mesh_samples=int(sum(valid[ids])),inside=int(sum(inside[ids])),direct_ground=len(d),abs_p95_m=round(np.percentile(abs(d),95),3) if len(d) else '',over_25cm=int(sum(abs(d)>.25)),dominant=Counter(n[ids][valid[ids]]).most_common(1)[0][0]))
    write('tiles.csv',data)
    return data

def main():
    req=requests()
    a=json.loads((out/'scene.json').read_text())['items']
    f=surface(out/'Livingston.glb')
    old=check(a,f)
    tiles=audit_grid(f)
    field=root/'master-round-6/field-2026-12-17'
    gps=Transformer.from_crs(4326,6526,always_xy=True)
    cameras=[]
    for r in csv.reader((field/'meta.csv').open()):
        if r[2]:
            x,y=gps.transform(-float(r[3]),float(r[2]))
            cameras.append(dict(id=r[0],zone=zone(x-155000,y-187000),E=round(x,2),N=round(y,2),true_heading=r[5],when=r[1]))
    write('cameras.csv',cameras)
    inv=[];positions=set()
    def enter(id,k,q,h,confidence,status,src,missing,dim='',yaw='',near=''):
        z=zone(*q);sz,mesh=f.sample(q)
        diff=round((h-sz)*1000,2) if np.isfinite(sz) else ''
        inv.append(dict(id=id,zone=z,feature=k,E=round(q[0]+155000,5),N=round(q[1]+187000,5),H=round(h,5),presence=confidence,placement='estimated',status=status,source=src,missing=missing,field_check='LIV-'+z,mesh=mesh,support_delta_mm=diff,model_size_m=dim,angle_ccw_E=yaw,legacy_vertex_distance_m=near))
    moved=[np.array(m['moveFrom'][:2]) for m in a if m.get('moveFrom')]
    for d,file,i,r,q,k in records():
        if k=='planter' and any(np.linalg.norm(q-m)<.01 for m in moved):continue
        h=float(r.get('base_H') or r.get('H'))
        near=round(old.query([*q,h])[0],3)
        ref=d+'/assets/'+file+'#L'+str(i)
        claim='inferred';gap='quantity, dimensions and site fit'
        if d.endswith('lucy') and k in ['umbrella','round cafe table']:
            claim='verified';ref+=' + owner confirmation and overhead image'
            gap='size, finish and furniture arrangement'
        if d=='master-round-7' and r['site']=='patio' and k in ['round table','picnic table']:
            claim='verified';ref+=' + IMG_0952–0958';gap='mobile furniture offsets and dimensions'
        loc=(k,round(q[0],2),round(q[1],2))
        state='prior log, proximity only' if near<.8 else 'prior log, verify geometry'
        if loc in positions: state='check co-location'
        positions.add(loc)
        enter('LIV-'+d.replace('master-round-','R').upper()+'-'+file[:4].upper()+'-'+str(i),k,q,h,claim,state,ref,gap,near=near)
    from components import extract
    for name,label,q,h in extract(f):
        key='LIV-MESH-'+re.sub('[^A-Z]+','-',label.upper())+'-%07d-%07d'%(round((q[0]+55)*1000),round(q[1]*1000))
        gap='verify persistence, size and fit'
        if label=='disc lamp head':gap='lamp head axis only, support height sampled from floor, check paired heads and pole'
        enter(key,label,q,h,'inferred','legacy mesh component','Livingston.glb / '+name,gap)
    for m in a:
        enter(m['id'],m['type'],m['xy'],m['H'],m['confidence'],'repositioned' if m.get('moveFrom') else 'reconstructed',m['source'],m['missing'],' × '.join(map(str,m['dimensions'])),m['yaw'])
    for z,r in req.items():
        candidates=[t for t in tiles if t['zone']==z]
        assert candidates
        inv.append(dict(id='LIV-GAP-'+z,zone=z,feature=r['location'],E='',N='',H='',presence='unknown',placement='unresolved extent',status='open area review',source=r['existing'],missing=r['missing'],field_check=r['id'],mesh='',support_delta_mm='',model_size_m='',angle_ccw_E='',legacy_vertex_distance_m=''))
    assert len(inv)==len({r['id'] for r in inv})
    write('inventory.csv',inv)
    flags=[]
    for c in rows(source.parent/'campus-contacts.csv'):
        if abs(float(c['reference_minus_combined_mm']))<=50 or c['group'].endswith('high light'):continue
        flags.append(dict(zone=zone(*xy(c)),**c))
    write('grade-review.csv',flags)
    summary=[]
    for z,label in zones().items():
        subset=[i for i in inv if i['zone']==z and i['presence']!='unknown']
        logs=[i for i in subset if i['status'] not in ['reconstructed','repositioned']]
        grid=[r for r in tiles if r['zone']==z]
        summary.append(dict(zone=z,name=label,prior=len(logs),verified_presence=sum(i['presence']=='verified' for i in subset),inferred=sum(i['presence']=='inferred' for i in subset),added=sum(i['status']=='reconstructed' for i in subset),moved=sum(i['status']=='repositioned' for i in subset),near_checks=sum(i['status'] in ['check co-location','prior log, verify geometry'] for i in logs),camera_origins=sum(i['zone']==z for i in cameras),cells=len(grid),ground_samples=sum(t['direct_ground'] for t in grid),over_25cm=sum(t['over_25cm'] for t in grid),legacy_grade_flags=sum(i['zone']==z for i in flags),status='open',gap=req[z]['missing']))
    write('zones.csv',summary)
    print(Counter(i['presence'] for i in inv),Counter(i['status'] for i in inv))
    print(len(cameras),len(tiles),len(flags),sum(t['direct_ground'] for t in tiles))
if __name__=='__main__':main()
