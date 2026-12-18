from pathlib import Path
import csv,hashlib
batch=Path('../../../master-round-6/field-2026-12-17')
hashes={s.split()[1]:s.split()[0] for s in (batch/'SHA256SUMS').read_text().splitlines()}
notes=['Five-row parking corner, two adjacent faces','Four-light parking stack with paired door','Owner locates opposite three-light stack inside courtyard','Garden link toward B, view through low opening','Two levels of glass, columns and rack edge','Upward view of grille, seat provisional','95 plaque at street jamb, projecting shade bars','Crosspiece, punched side openings, six visible front lights and far pair']
seen=[]
with open('sources.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerows(csv.reader(open('../round-3/sources.csv')))
 for r in csv.DictReader(open('../../round-7/evidence.csv')):
    if r['rutgers_id']!='4179' or r['chat']!='3':continue
    fp=Path('../../../')/r['original']
    assert hashlib.sha256(fp.read_bytes()).hexdigest()==hashes['originals/'+fp.name]
    idx=int(fp.stem[-4:])-1013
    seen.append(idx)
    w.writerow(['Owner '+fp.stem,str(fp),'2026-12-17',r['feature'],notes[idx],'Visible detail only, dimensions approximate','Private reference only'])
 assert sorted(seen)==list(range(8))
 for author,url,dt,section,feature,conf in [
 ('Andy','HANDOFF.md','2026-12-17','1015','Courtyard opposite parking','Confirmed side'),
 ('Walk Around','https://www.youtube.com/watch?v=xCI4uv9-J_U&t=29s','2021-08-15','0:29–34','Portal to green corner order','medium'),
 ('sphaghetto','https://www.youtube.com/watch?v=CMvTzCRFfQE','2024-05-20','0:03 and 4:14','Interior only','excluded'),
 ('Rutgers Residence Life','../../../phase-1a/cache/Livingston-Apartments-C-Floor-Plans.pdf','2026-12-17 reviewed','C L1 L3 L4','Parking center break, east court edge and upper projection sequence','medium'),
 ('Round 6','../../../master-round-6/assets/Livingston.glb','2026-12-17 checked','host','Integrated fingerprint and actual mesh contacts','digital only'),
 ('C Round 3','../round-3/model.glb','2026-12-17 checked','baseline','Triangle and material comparison','digital only')]:
    w.writerow([author,url,dt,section,feature,conf,'Reference only'])
