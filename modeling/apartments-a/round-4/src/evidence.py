from pathlib import Path
import csv,hashlib
def rows(p):return list(csv.reader(open(p)))
reg=rows('../round-3/sources.csv')
for f,digest,use,feature in rows('field.csv')[1:]:
 path=Path('master-round-6/field-2026-12-17/originals')/f
 assert hashlib.sha256((Path('../../..')/path).read_bytes()).hexdigest()==digest
 reg.append([f[4:8],'Owner',path,'2026-12-17',use,feature,'see HANDOFF','Private inspection only'])
reg.extend([['Prior','RUlive','modeling/apartments-a/round-3/model.glb','2026-12-16','standalone','prior delivery','high','internal'],['Host','RUlive','master-round-6/assets/Livingston.glb','2026-12-17','expanded','site contacts and accepted root','high','internal'],['V7','Walk Around and Becoming Rutgers','VIDEO.md','review 2026-12-17','plaza','historical storefronts and stair cue','medium','link only']])
with open('sources.csv','w') as f:csv.writer(f).writerows(reg)
