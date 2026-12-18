from pathlib import Path
import csv,hashlib,sys,os
folder=Path.cwd()
old=Path('..')/sys.argv[1]
def read(f):return list(csv.DictReader(open(f,encoding='utf-8-sig')))
r=read(old/'sources.csv')
print('register',list(r[0]))
field=read('field.csv')
for a in field:
 row=next(i for i in read('../../round-7/evidence.csv') if i['chat']=='1' and Path(i['original']).name==a['original'])
 p=Path('../../..')/row['original']
 assert hashlib.sha256(p.read_bytes()).hexdigest()==a['verified_sha256']
 if any(a['original'] in e.get('url_or_path','') for e in r):continue
 r.append(dict(zip(r[0],[row['rutgers_id']+'-F7-'+p.stem,row['rutgers_id'],'Owner',p.name,str(p),'2026-12-17','','2026-12-17',row['use'],row['feature'],'Measured' if p.suffix=='.glb' else 'Observed','medium','See HANDOFF and PHOTOS_NEEDED. Local registration only.','Private inspection only','Owner',a['verified_sha256']])))
building=row['rutgers_id']
for key,path,decision in [('R7-HOST',Path('../../../master-round-6/assets/Livingston.glb'),'Expanded host and contacts'),('R7-PRIOR',old/'model.glb','Accepted standalone reference')]:
 digest=hashlib.sha256(path.read_bytes()).hexdigest()
 r.append(dict(zip(r[0],[building+'-'+key,building,'RUlive',path.name,str(path),'','','2026-12-17','Local project',decision,'Comparison','high','Prior references retained for lineage. Use expanded host for this revision.','Local review','RUlive',digest])))
with open('sources.csv','w') as f:
 w=csv.DictWriter(f,r[0].keys());w.writeheader();w.writerows(r)
