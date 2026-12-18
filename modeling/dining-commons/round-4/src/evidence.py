"""Reference register update. No personal camera data."""
from pathlib import Path
import csv,hashlib
source=list(csv.reader(open('../round-3/sources.csv')))
extra=[]
for r in csv.DictReader(open('../../round-7/evidence.csv')):
 if r['chat']!='4' or '4176' not in r['rutgers_id']:continue
 path=Path('../../..')/r['original']
 digest=hashlib.sha256(path.read_bytes()).hexdigest()
 batch={l[66:]:l[:64] for l in (path.parents[1]/'SHA256SUMS').read_text().splitlines()}
 assert digest==batch[str(path.relative_to(path.parents[1]))]
 n=path.stem[-4:]
 key='4176-R4-'+('Link' if r['building']=='Bridge' else 'Hall')+n
 features={'0969':'4160 bank and soffit under bridge from NE-facing axis','1021':'Avenue Eats at end of open arcade under triangle','1022':'other pair in second glazed bay','0971':'two narrow lights facing NW','0972':'fixed left horizontal glazing and right bank','0973':'circular approach and tree sightline'}
 extra.append([key,r['rutgers_id'],'Owner',path.stem,str(path),'2026-12-16' if 'night' in str(path) else '2026-12-17','','2026-12-17',r['use'],features.get(n,r['feature']),'field photo','layout','visibility only, no metric tie','private inspection only','owner',digest])
for id,title,by,date,t,decision in [('xCI4uv9-J_U','Walking - Rutgers University-New Brunswick, Livingston Campus','Walk Around','2021-08-15','13:25 14:05 14:18 14:23','Club, bridge, historical transom'),('igBbSsBcYHM','Livingston Dining Commons Opens','Rutgers Today','2011-09-30','00:02 00:04 00:06 00:08','Stair, link and reverse'),('1k9PSDZuCeQ','Places to Eat on Livingston Campus','Rutgers Global','','00:03 00:14 00:29','context only')]:
 extra.append(['4176-R4-'+id,'4176',by,title,'https://www.youtube.com/watch?v='+id,'',date,'2026-12-17',t,decision,'playback','context','historical','player only',by,''])
with open('sources.csv','w') as f:csv.writer(f).writerows(source+extra)
with open('bridge/sources.csv','w') as f:
 w=csv.writer(f);w.writerow(source[0])
 for r in extra:
  if 'Link' in r[0] or 'playback' in r:
   c=r.copy()
   if not c[4].startswith('http'):c[4]='../'+c[4]
   w.writerow(c)
