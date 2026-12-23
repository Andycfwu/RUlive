"""Measured areas and footprint/coverage accounting from the actual exchange."""
from core import *
import dem,sample,shapely as sh,xml.etree.ElementTree as ET



def connected(keys):
    rest=set(keys);sizes=[]
    while rest:
        q=[rest.pop()];size=0
        while q:
            i,j=map(int,q.pop().split('_'));size+=1
            for x,y in [(i+1,j),(i-1,j),(i,j-1),(i,j+1)]:
                k=f'{x}_{y}'
                if k in rest:q.append(k);rest.remove(k)
        sizes.append(size)
    return sorted(sizes,reverse=True)

def prepare():
    c=cells()
    ref=read(REG/'coverage.json')
    active={k:r for k,r in c.items() if r['status']!='excluded'}
    profiles=read(O/'height-evidence.json')['profiles']
    tiles=read(O/'tiles.json')
    assert set(active)==set(a['key'] for a in tiles)
    assets=read(O/'assets.json')
    stats={}
    for k in active:
        folder=O/'cells'/k
        m=read(folder/'source.json')
        geo=read(folder/'geometry.json')
        assert geo['input_sha256']==sha(folder/'source.json')
        assert [a['lod'] for a in geo['assets']]==([] if sample.owner().covers(sh.box(*bounds(k))) else [0,1])
        assert all(a['campuses']==active[k]['campuses'] for a in geo['assets'])
        stats[k]=dict(campuses=active[k]['campuses'],mask_counts=m['counts'],area_m2=active[k]['area_m2'],geometry=geo['owner'],
            measurements=m['observations'],source_sha256=sha(folder/'source.json'),geometry_sha256=sha(folder/'geometry.json'))
    assert len(assets)==sum(len(read(O/'cells'/k/'geometry.json')['assets']) for k in active)
    rows=[];by={}
    for name in [*read(SEED)['centers'],'unique']:
        keys=[k for k,r in active.items() if name=='unique' or name in r['campuses']]
        rr=[r for r in profiles if name=='unique' or r['campus']==name]
        refarea=ref['total'] if name=='unique' else ref['campuses'][name]
        aa=[a for a in assets if a['cells'][0] in keys]
        counts=np.sum([stats[k]['mask_counts'] for k in keys],axis=0).tolist()
        area_keys=[k for k in keys if name=='unique' or active[k]['campus_area_m2'].get(name,0)>0]
        assert len(area_keys)==refarea['cells'] and sum(counts)==62500*len(keys)
        by[name]=dict(cells=len(keys),REG_area_cells=len(area_keys),attribution_only=sorted(set(keys)-set(area_keys)),edge_connected=connected(keys),grid_m2=sum(counts),REG_area_m2=refarea['area_m2'],
            valid_raster_m2=sum(counts)-counts[0]-counts[4],mask_counts=counts,
            unique_mesh_cells=len(aa)//2,asset_bytes_by_lod=[sum(a['bytes'] for a in aa if a['lod']==i) for i in [0,1]],
            assigned_IDs=len(rr),ground_estimates=sum(r['ground_m'] is not None for r in rr),roof_estimates=sum(r['roof_m'] is not None for r in rr))
        rows.append([name,len(keys),len(area_keys),refarea['area_m2'],*counts,len(rr),by[name]['ground_estimates'],by[name]['roof_estimates']])
    table(O/'accounting.csv','campus cells REG_area_cells REG_area_m2 unknown_m2 observed_m2 DEM_m2 R8_m2 cutouts_m2 transition_m2 IDs ground roofs',rows)
    reasons=[]
    for k,r in c.items():
        if k not in active:reasons.append([k,'excluded',62500,'REG affiliate, no mesh or active raster'])
        else:
            counts=stats[k]['mask_counts']
            if counts[0]:reasons.append([k,'unknown',counts[0],'no elevation'])
            if counts[4]:reasons.append([k,'cutouts',counts[4],'no R8 hit in ownership, leave open'])
            if not counts[1]:reasons.append([k,'no direct mask',0,'R8 precedence or outside available nonwithheld class 2 windows'])
            if not read(O/'cells'/k/'geometry.json')['assets']:reasons.append([k,'reference only',62500,'R8 owns entire cell'])
    table(O/'missing.csv','key reason grid_m2 detail',reasons)
    planning={r['campus']:{k:int(v) for k,v in r.items() if k!='campus'} for r in csv.DictReader((O/'planning-area.csv').open())}
    for name in by:by[name]['planning_pixel_centres']=planning[name]
    report=dict(review='review.json',planning_area='planning-area.csv',as_of_utc='2026-12-20',status='Generated local terrain, no served coverage claim',mask=sample.MASK,
         total=by.pop('unique'),campuses=by,unknown_campus=sum(r['campus'] is None for r in profiles),
         assigned_basis='REG building campus. Total includes null campus. Shared cells counted per campus and once in total. Physical cell area differs from planning-area union.',
         excluded=ref['excluded_cells'],missing='missing.csv',cells=stats)
    save(O/'coverage.json',report)
    print(report['total'])
    blocks={p.name:dict(bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(C.glob('*.lzw'))}
    for b in blocks:
        k=tuple(map(int,b[:-4].split('-')));fn,offset,size=dem.info(k)
        assert size==blocks[b]['bytes']
        blocks[b].update(byte_offset=offset,source=k[0])
    meta={}
    for tag in sorted({a['source'] for a in blocks.values()}):
        p=C/(dem.name(tag)+'.xml');h=p.with_suffix('.hdr')
        root=ET.fromstring(p.read_bytes())
        meta[tag]=dict(url=dem.url(tag),xml=dem.url(tag,True),begin=root.findtext('.//begdate'),end=root.findtext('.//enddate'),publication=root.findtext('.//pubdate'),
                      header_sha256=sha(h),xml_sha256=sha(p),header_bytes=h.stat().st_size,xml_bytes=p.stat().st_size)
    paths=[REG/k for k in ['buildings.geojson','cells.json','catalog.csv','delta.csv','coverage.json','campus-areas.geojson','provenance.json']]
    paths+=[R/'out/sources.json',R/'out/height-evidence.json',R/'out/structures.json',R/'checks/review-stations.csv',R/'checks/livingston-release.json',
            M/'master-round-8/assets/assembly.json',M/'master-round-8/assets/Livingston.glb',M/'campus-map/outdoors.js',M/'master-round-9/src/livingston.js',
            M/'master-round-7-plaza/tools/surface_read.py',M/'modeling/round-8/ground.py',M/'modeling/round-8/baseline.json',M/'modeling/student-center/round-6/contacts.csv',
            M/'modeling/student-center/round-6/stations.csv',SEED,M/'modeling/round-10/README.md']
    paths.extend(R/'src'/name for name in ['acquire.py','terrain.py','heights.py','sources.py','structures.py'])
    peers=read(B/'checks/peers.json')
    assert not peers['changed_during_check']
    for path,h in peers['inputs'].items():assert sha(Path(path))==h,path
    assert all(sha(Path(k))==v for k,v in read(O/'height-evidence.json')['inputs'].items())
    lidar=read(C/'observations.json')['sources']
    for tag,item in lidar.items():
        src=read(R/'out/sources.json')['tiles'][tag]
        item.update(original_laz_sha256=src['sha256'],original_laz_bytes=src['source_bytes'],url=src['url'])

    info=dict(as_of_utc='2026-12-20',credit='Map services and data available from U.S. Geological Survey, National Geospatial Program.',
        terms='Public domain USGS https://www.usgs.gov/faqs/what-are-terms-uselicensing-map-services-and-data-national-map . Rutgers GIS and private assets remain under source terms. Local only.',
        project='NJ_NE6County_B23',crs='EPSG:6526, NAVD88 metres',cells='250 m square. Half-open east and north. Projected X=E-155235 Y=H-35 Z=187849-N.',
        mask=sample.MASK,observed='class 2 excluding withheld flags and reserved shots. Raw source retained in place. GPS spans of entire source crops do not date each pixel.',
        raw=lidar,source_units='NJ NAD83(2011) EPSG:6527, NAVD88 Geoid18 US survey feet times 1200/3937. R9 offsets already in metres.',
        dem='EPSG:26918, 1 m NAVD88. Bilinear sampling at output cell centres. Source COG blocks acquired only where needed. May incorporate the same flights.',
        products=meta,blocks=blocks,block_bytes=sum(a['bytes'] for a in blocks.values()),retained_download_bytes=sum(a['bytes'] for a in blocks.values())+sum(a['header_bytes']+a['xml_bytes'] for a in meta.values()),
        r8=read(O/'r8.json'),mask_policy='R8 actual floor hits take priority. Reserve enclosed openings. 5 m smooth exterior transition. KIT owns additional finishes.',
        input_sha256={**read(B/'checks/anchor-inputs.json'),**{str(p):sha(p) for p in paths}},peer_inputs=peers['inputs'],pending=peers['pending'],
        exchange_sha256={p.name:sha(p) for p in sorted(O.iterdir()) if p.is_file() and p.name!='provenance.json'})
    save(O/'provenance.json',info)
    print('new retained download bytes',info['retained_download_bytes'])
if __name__=='__main__':prepare()
