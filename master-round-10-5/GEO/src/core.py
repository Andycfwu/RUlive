from pathlib import Path
import hashlib,io,os,json,tempfile,csv
import numpy as np
B=Path(__file__).resolve().parents[1]
M=B.parents[1]
T=M.parent/'RUlive-worktrees'
O=B/'out'
C=B/'cache'
R=T/'r9-ground/modeling/round-9/work/GEO'
REG=T/'r10-building-3/modeling/round-10/work/REG/out'
SEED=M/'modeling/round-10/seed.json'
F=-9999.
FT=1200/3937
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def read(p):return json.loads(p.read_bytes())
def put(p,b):
    p.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:f.write(b)
    os.replace(f.name,p)
def save(p,obj):put(p,(json.dumps(obj,separators=(',',':'),allow_nan=False)+'\n').encode())
def table(p,header,rows):
    s=io.StringIO()
    w=csv.writer(s,lineterminator='\n')
    w.writerow(header.split())
    w.writerows(rows)
    put(p,s.getvalue().encode())
def cells():
    return {r['key']:r for r in read(REG/'cells.json')['cells']}
def bounds(k):
    x,y=[int(a)*250 for a in k.split('_')]
    return [x,y,x+250,y+250]
def pick(args):
    c={k:v for k,v in cells().items() if v['status']!='excluded'}
    if not args or 'all' in args:return list(c)
    return [k for k,v in c.items() if k in args or ('pilots' in args and v['pilots']) or set(args)&set(v['campuses'])]
