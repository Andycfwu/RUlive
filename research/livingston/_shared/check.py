"""Audit published survey outputs independently of the publication functions."""
from pathlib import Path
from collections import defaultdict
import csv,hashlib,numpy as np,sys
from PIL import Image
home=Path(__file__).resolve().parent;root=home.parents[2]
def read(p):
 with p.open() as f:return list(csv.DictReader(f))
def verify(p,record):
 assert p.stat().st_size==int(record['bytes'])
 with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==record['sha256']
 print('OK',p.name,record['sha256'])
if '--inputs' in sys.argv:
 for row in read(root/'phase-1a/sources/assets.csv'):
  name=row['source_file']
  if name.endswith(('.laz','.tif')):verify(root/'phase-1a/cache'/name,row)
  if name in ['LIV.json','rutgers_terms.json']:verify(root/'phase-1a/sources'/name,row)
 if (home/'south.csv').exists():
  for row in read(home/'south.csv'):verify(home/row['file'],row)
for k in [4176,4181,4146,4153,4147,4145,4154,4152]:
 p=home.parent/str(k)/'measurements'
 if not (p/'levels.csv').exists():print(k,'NOT YET TESTED');continue
 rings=read(p/'footprint.csv')
 assert len([r for r in rings if r['anchor']])==2
 assert all(rings[0][col]==rings[-1][col] for col in ['E','N'])
 for j,row in enumerate(rings):
  assert int(row['vertex'])==j
  assert abs(float(row['glTF_X'])+155235-float(row['E']))<1e-6
  assert abs(187849-float(row['glTF_Z'])-float(row['N']))<1e-6
 levels=read(p/'levels.csv');groups=defaultdict(list)
 for item in read(p/'surface_cells.csv'):
  if item['patch']:groups[item['patch']].append(item)
 assert set(groups)==set(row['id'] for row in levels)
 for row in levels:
  grp=groups[row['id']]
  assert len(grp)==int(row['cells']) and sum(int(r['count']) for r in grp)==int(row['returns'])
  med=np.percentile([float(c['H_NAVD88']) for c in grp],[10,50,90])
  assert np.max(np.abs(med-[float(row[j]) for j in ['p10','H_NAVD88','p90']]))<.0011
  assert row['confidence'] in ['medium','high'] and row['UTC'].startswith('20')
 coverage=read(p/'coverage.csv')
 assert all(c['valid_in']==c['pixels_in'] and c['valid_approach']==c['pixels_approach'] and c['black_RGB_both']=='0' for c in coverage)
 im=np.asarray(Image.open(p/'plan.png').convert('RGB'))
 assert np.std(im[:,:im.shape[1]//3,:])>25
 print(k,len(rings),'vertices',len(levels),'groups',len(coverage),'tiles · anchor inverse, closure, level counts, sample quantiles ±1.1 mm, pixel masks and plan color variance OK')
