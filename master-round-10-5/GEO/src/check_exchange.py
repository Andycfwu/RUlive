"""Consumer regression checks against the actual packet."""
from core import *
import sys,rasterio,shapely as sh
sys.path.insert(0,str(O))
import sample
def run():
    assert sha(O/'sample.py')==sha(B/'src/sample.py')
    a=read(O/'review.json')
    assert set(a['tiles'])==set(pick([]))
    for k,r in a['tiles'].items():
        p=O/r['path']
        assert sha(p)==r['sha256']
        with rasterio.open(p) as ds:
            assert ds.crs.to_epsg()==6526 and list(ds.bounds)==bounds(k) and ds.nodata==255
            bits=ds.read(1)
        assert np.max(bits)<128 and [int(((bits&int(q))!=0).sum()) for q in a['flags']]==r['counts']
    ids={f['id'] for f in read(REG/'buildings.geojson')['features']}
    checks={}
    for fn in ['heights','contacts','wall-support']:
        rows=list(csv.DictReader((O/(fn+'.csv')).open()))
        assert len(rows)==len(ids) and {r['id'] for r in rows}==ids
        checks[fn]=len(rows)
    rows={a['id']:a for a in read(O/'height-evidence.json')['profiles']}
    assert all(a['roof_m'] is None for a in rows.values() if a['role']=='hold')
    assert all(rows[k]['ground_m'] is None for k in ['8314','8315','9006'])
    q=sample.sample
    checks.update(street=q(155353.65428,187686.390621,layer='Paths / Student Center plazas'),
        plaza=q(155328.615049,187616.615015),under=q(155363.786044,187816.181262,layer='Paths / Walks and forecourts'),
        over=q(155363.786044,187816.181262,layer='Bridge / Garden deck'),opening=q(155095.378648,187590.175491),
        excluded=q(153375,185125),davison=q(155273.5,183256.5),weeks=q(153415.5,187758.5),
        ravine=q(155521.2,183459.5),bridge17=q(154060.5,187853.5),edge=q(154000.,185250.))
    assert checks['street']['H']==36.67 and checks['plaza']['H']==35.26
    assert checks['over']['H']>checks['under']['H']+1 and checks['under']['stacked']
    assert checks['opening']['H'] is None and checks['excluded']['H'] is None
    assert checks['weeks']['review']&8 and checks['davison']['review']&16
    assert checks['ravine']['review']&4 and checks['bridge17']['review']&2
    assert checks['edge']['key']=='616_741' and checks['edge']['H'] is not None
    assert q(155353.65428,187686.390621,layer='absent')['H'] is None
    for v in (float('nan'),float('inf')):
        try:q(155000,v)
        except ValueError:pass
        else:raise AssertionError('nonfinite coordinates accepted')
    save(B/'checks/exchange.json',checks)
    print('Exchange checks passed')
if __name__=='__main__':run()
