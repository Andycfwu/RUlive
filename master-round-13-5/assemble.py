from repairs import *
import hashlib,collections,math
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':'),allow_nan=False))
Q=A['QA']/'trial-1565b72d3ac6-1798067762767'
assert digest(Q/'manifest.json')=='93dc8b41063de700723da418c1978cb256a46cf355b8191d1f26e96b82091632'
assert digest(R/'manifest.json')=='355ef73a726af5e964c0676a7db7b7fc06f49881a18a240a795e5b0e63ac9712'
assert digest(M/'master-round-12-5/proof/master.json').startswith('b53a32eb76ae')
pins={k:digest(p/'index.json') for k,p in A.items()};pin=D/'proof/peers.json'
if pin.exists():assert read(pin)==pins
else:save(pin,pins)
inv={r['id']:r for r in csv.DictReader(open(M/'modeling/round-13/inventory.csv'))}
assert len(inv)==738
trial=read(Q/'manifest.json')
assert trial['spatial']==m['spatial'] and trial['protected']==m['protected']
def decisions(j):
 return {a['id']:(a['decision'],sorted((v['lod'],v['sha256']) for v in a.get('variants',[]))) for a in j['buildings']}
for k,p in A.items():
 if k=='QA':continue
 j=read(p/'index.json');assert decisions(j)==decisions(read(Q/(k+'-index.json')))
 if k!='GEN':assert set(decisions(j))=={i for i,r in inv.items() if r['owner']==k and r['status']=='candidate'}
 for a in j['buildings']:
  for v in a.get('variants',[]):assert j['files'][v['path']]==v['sha256'] and digest(p/v['path'])==v['sha256']
ids=set(i for i,l in new);assert len(ids)==583 and len(new)==1175
assert [a for a in trial['assets'] if a['id'][9:] not in ids]==[a for a in m['assets'] if a['id'][9:] not in ids]
origin={(a['id'],a['lod']):a for a in m['assets']};log=[];bounds={};variants={};out=[];checks=[]
for a in trial['assets']:
 i=a['id'][9:];l=a['lod']
 if a['kind']!='building' or i not in ids:
  out.append(a);continue
 assert inv[i]['status']=='candidate'
 b=new[i,l].read_bytes();assert sha(b)==a['sha256']
 row=origin[a['id'],0].copy()
 assert all(row[k]==a[k] for k in ['id','bounds','cells','campus','kind','source'])
 if i in runs:b=facades(i,l,b,log)
 if i=='3749' or any(r['id']==i for r in contacts):b=foundations(i,l,b,log)
 h=sha(b);path='assets/'+h+'.glb'
 if not (D/path).exists():(D/path).write_bytes(b)
 assert digest(D/path)==h
 row.update(path=path,lod=l,sha256=h,bytes=len(b))
 out.append(row);variants[h]=dict(id=i,lod=l,owner=inv[i]['owner'],input=a['sha256'],changed=h!=a['sha256'])
 j,_,get=parse(b)
 assert not any(any(k in node for k in ('scale','rotation','matrix','translation')) for node in j['nodes'])
 pts=np.vstack([get(p['attributes']['POSITION']) for mesh in j['meshes'] for p in mesh['primitives']]).astype(float)
 assert np.isfinite(pts).all()
 lo,hi=pts.min(0),pts.max(0)
 if i not in bounds:bounds[i]=[lo,hi]
 else:bounds[i]=[np.minimum(lo,bounds[i][0]),np.maximum(hi,bounds[i][1])]
 if l==1:
  # Heuristic triage, not proof that a real facade is missing. Test the vertical
  # area of the largest unbroken triangle pair, material/texture and mesh complexity.
  big=0;area=0;count=0;tex=False
  for t,p,_ in triangles(b):
   n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);v=np.linalg.norm(n[:,[0,2]],axis=1)*.5
   big=max(big,float(v.max()));area+=float(v.sum());count+=len(t);tex|='TEXCOORD_0' in p['attributes']
  checks.append(dict(id=i,owner=inv[i]['owner'],triangles=count,uv=tex,maxWallTriangle=round(big,1),verticalArea=round(area,1),review=big>50 and (count<100 or not tex and count<320)))
assert len(variants)==1175 and len(checks)==583
assert sum(len({(r['E'],r['N']) for r in item.get('contacts',[]) if 'E' in r}) for item in log)==8
assert sum(x['changed'] for x in variants.values())==17
assert len({(a['id'],a['lod']) for a in out})==len(out)
m.update(assets=out,version='r13.5-local')
# Separate render bounds, including all levels of detail. Keep lookup, collision
# and spatial membership authoritative. Expand frustum tests, never shrink them.
extents={}
for i,(lo,hi) in bounds.items():
 a=origin['building:'+i,0]['bounds']
 extents['building:'+i]=[round(x,4) for x in [min(a[0],155235+lo[0])-.01,min(a[1],187849-hi[2])-.01,max(a[2],155235+hi[0])+.01,max(a[3],187849-lo[2])+.01,lo[1]-.01,hi[1]+.01]]
save(D/'engine/volumes.json',extents);save(D/'manifest.json',m)
save(D/'proof/repairs.json',log);save(D/'proof/variants.json',variants)
with (D/'proof/screen.csv').open('w') as f:
 w=csv.DictWriter(f,fieldnames=checks[0]);w.writeheader();w.writerows(checks)
save(D/'proof/poses.json',[r for k in ('grades','views') for r in read(Q/(k+'.json'))['records'] if r['tag'] in ('mid','grade','reverse','far') and r['id'] in ids])
print(len(out),'assets',len(variants),'variants',sum(int(r['review']) for r in checks),'screen flags')
