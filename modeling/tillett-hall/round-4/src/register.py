import hashlib,csv
from pathlib import Path
batch=Path('../../../master-round-6/field-2026-12-17')
hashes={s.split()[1]:s.split()[0] for s in (batch/'SHA256SUMS').read_text().splitlines()}
with open('sources.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerows(csv.reader(open('../round-3/sources.csv')))
 for r in csv.DictReader(open('../../round-7/evidence.csv')):
    if r['rutgers_id']!='4146' or r['chat']!='3':continue
    fp=Path('../../../')/r['original'];digest=hashlib.sha256(fp.read_bytes()).hexdigest()
    assert digest==hashes['originals/'+fp.name]
    w.writerow(['4146-FD'+fp.stem[-4:],4146,'Owner',fp.stem,str(fp),'2026-12-17','','2026-12-17',r['use'],r['feature'],'Observed','high visible only','No scan or absolute levels','Private reference only','Owner',digest])
 w.writerow(['4146-V16',4146,'Rutgers Learning Centers','Livingston Learning Center Virtual Tour','https://www.youtube.com/watch?v=UcBUoZuD94o','','','2026-12-17','00:00–00:08 samples','Plaque and sidelight','Observed','high detail','Cut to corner','Link and notes only','Rutgers Learning Centers',''])
