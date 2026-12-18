import os,csv,hashlib,sys
from pathlib import Path
from pyproj import Transformer
root=Path(__file__).resolve().parents[4]
f=root/'master-round-6/field-2026-12-17'
guide=int(sys.argv[1]);keys={5:['4153','4152'],8:['4181'],10:['4178','4180']}[guide]
imagebook=(f/'index.html').read_text()
sums=dict((v,k) for k,v in [line.split(maxsplit=1) for line in (f/'SHA256SUMS').read_text().splitlines()])
meta={row[0]:row for row in csv.reader((f/'meta.csv').open())}
tr=Transformer.from_crs(4326,6526,always_xy=True)
for r in csv.DictReader((root/'modeling/round-7/evidence.csv').open()):
 if r['chat']!='2' or r['rutgers_id'] not in keys:continue
 p=root/r['original'];assert hashlib.sha256(p.read_bytes()).hexdigest()==sums['originals/'+p.name]
 assert (root/r['preview']).is_file()
 row=meta[p.stem];x,y=tr.transform(-float(row[3]),float(row[2]))
 print(p.stem[4:],row[1][-8:],round(x-155000,1),round(y-187000,1),round(float(row[5])),p.stem in imagebook)
for r in csv.DictReader((f/'coverage.csv').open()):
 if int(r['page'])==guide:print(r['item'],r['photos'],r['finding'][:135])
