"""Snapshot real R10 dependencies or label integrated R9 fallback screens."""
from core import *
from contacts import heights
import sample,csv,pyproj
def run():
    report=dict(inputs={},pending=[],status={},checks={})
    def file(slug,who,name,old=None):
        p=T/f'r10-{slug}/modeling/round-10/work/{who}/out'/name
        if p.exists():label='R10'
        else:
            report['pending'].append(str(p))
            if old is None:return None
            p=old;label='R9 reference only'
        report['status'][who+' '+name]=label
        report['inputs'][str(p)]=sha(p)
        if p.suffix=='.csv':
            with p.open() as f:return list(csv.DictReader(f))
        return read(p)
    check=report['checks'];ref=M/'master-round-9'
    registry=file('building-3','REG','buildings.geojson')
    check['registry']=len(registry['features'])
    assert all(sha(Path(k))==v for k,v in read(O/'height-evidence.json')['inputs'].items()),'REG changed, rerun heights'
    file('building-3','REG','cells.json')
    run=file('building-2','RUN','manifest.json',ref/'out/manifest.json')
    packaged={r['sha256'] for r in run.get('assets',[]) if r.get('kind')=='terrain'}
    check['matched_terrain_hashes']=sum(a['sha256'] in packaged for a in read(O/'assets.json'))
    profiles={p['id']:p for p in read(O/'height-evidence.json')['profiles']}
    gen=file('building-1','GEN','contacts.csv')
    prior=file('building-1','GEN','provenance.json',ref/'GEN/out/provenance.json')
    if gen is not None:check['GEN_rows']=len(gen)
    buildings=prior.get('buildings',{})
    if isinstance(buildings,dict):
        comparisons=[]
        for k,b in buildings.items():
            if k in profiles and isinstance(b,dict) and b.get('grade') is not None and profiles[k]['ground_m'] is not None:
                comparisons.append([k,round(profiles[k]['ground_m']-b['grade'],4),profiles[k]['roof_m'],b.get('roof')])
        check['GEN_deltas_id_grade_change_GEO_roof_GEN_roof']=comparisons
    tr=pyproj.Transformer.from_crs(4326,6526,always_xy=True)
    entries=file('building-4','WAY','entrances.geojson',ref/'WAY/out/entrances.geojson')
    way=[]
    for f in entries['features']:
        g=f.get('geometry')
        if not g or g['type']!='Point':continue
        p=f['properties']
        e,n=tr.transform(*g['coordinates'][:2]);info=sample.sample(e,n)
        way.append(dict(id=f.get('id',p.get('id')),status=p.get('status'),E=e,N=n,H=info['H'],source=info['source'],stacked=info['stacked'],mask=info['mask']))
    check['WAY']=way
    kit=file('site','KIT','placements.json',ref/'KIT/out/placements.json')
    if isinstance(kit,dict):kit=kit.get('placements',[])
    pts=[a for a in kit if isinstance(a,dict) and all(a.get(k)!=None for k in ['E','N','terrain_center'])]
    if pts:
        q=np.array([[a['E'],a['N']] for a in pts])
        h=heights(q,1)
        check['KIT_center_only']=[dict(id=a.get('id'),new_H=float(z) if np.isfinite(z) else None,delta_m=round(float(z-a['terrain_center']),4) if np.isfinite(z) else None) for a,z in zip(pts,h)]
    surf=file('site','KIT','surfaces.geojson')
    if surf:check['KIT_polygons']=len(surf.get('features',[]))
    file('qa','QA','matrix.csv')
    report['changed_during_check']=[p for p,h in report['inputs'].items() if not Path(p).exists() or sha(Path(p))!=h]
    save(B/'checks/peers.json',report)
    print(report['status'],report['changed_during_check'])
if __name__=='__main__':run()
