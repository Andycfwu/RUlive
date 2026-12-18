from read_mesh import load
from pathlib import Path
import numpy as np,json,struct
from hashlib import sha256
def read(f):
 data=Path(f).read_bytes();d=json.loads(data[20:20+struct.unpack_from('<I',data,12)[0]])
 names=[n['name'] for n in d['nodes'] if n.get('name','').startswith("RUL_B_")]
 print(len(names),[n['name'] for n in d['nodes'] if 'forecourts' in n.get('name','')])
 return {(n,m):t for n,m,t in load(f,lambda n:n.startswith('RUL_B_'))}
a=read('../round-4/model.glb');b=read('.work/master.glb')
print('keys',a.keys()^b.keys())
print('changes',[(k,len(a[k]),len(b[k])) for k in a.keys()&b.keys() if not np.array_equal(a[k],b[k])][:15])
for n,m in a:
 if n.startswith('RUL_B_Rear_'):
  t=a[n,m];t=t[t[:,:,1].min(1)>20]
  if len(t):print(n[-4:],m,len(t),t.min((0,1)).round(2),t.max((0,1)).round(2))
