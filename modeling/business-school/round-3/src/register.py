from pathlib import Path
import csv,sys
p=Path('sources.csv')
d=list(csv.reader(p.open()))
for r in csv.DictReader(Path('../../../modeling/round-7/evidence.csv').open()):
 if r['chat']!='2' or r['rutgers_id'] not in sys.argv[1:]:continue
 n=Path(r['original']).stem
 if any(n in str(x) for x in d):continue
 info={'source_id':n,'id':n,'building_id':r['rutgers_id'],'provider':'Owner','title':r['feature'],'url_or_path':'Private field batch '+n,'captured_date':'2026-12-17','checked_date':'2026-12-17','feature':r['feature'],'evidence_type':r['use'],'reuse':'Private inspection only','limitations':'Photo only, no scan'}
 a=[info.get(k,'') for k in d[0]];a[0]=n
 if len(d[0])!=16:a[1:4]=['Private field batch 2026-12-17',r['use'],r['feature']]
 d.append(a)
with p.open('w',newline='') as f:csv.writer(f).writerows(d)
