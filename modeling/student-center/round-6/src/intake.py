from pathlib import Path
import csv,hashlib,subprocess
root=Path('../../..')
for i in ['master-round-6/field-2026-12-17','research/livingston/field/2026-12-16-night']:
 d=root/i
 hashes={v[66:]:v[:64] for v in (d/'SHA256SUMS').read_text().splitlines()}
 for r in csv.DictReader(open(root/'modeling/round-7/evidence.csv')):
  if r['chat']!='4' or not r['original'].startswith(i):continue
  f=root/r['original']
  if not f.exists():print('missing',f);continue
  h=hashlib.sha256(f.read_bytes()).hexdigest();assert hashes[str(f.relative_to(d))]==h
  print(h,f)
