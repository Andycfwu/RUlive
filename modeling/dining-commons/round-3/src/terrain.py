from site4176 import *
import struct,hashlib
master=Path('../../../master-round-5/assets/RuLive-Master.glb')
assert hashlib.sha256(master.read_bytes()).hexdigest()=='7d65ac3a8071b264e6275d6ec19f15f9a8d9d8ead3442aae6e1536f659527061'
base_master=master
master=Path('../../../master-round-6-fit/assets/Livingston-fit.glb')
manifest=json.loads(master.with_name('assembly.json').read_text())
assert manifest['base']==hashlib.sha256(base_master.read_bytes()).hexdigest()
assert manifest['sha256']==hashlib.sha256(master.read_bytes()).hexdigest()
assert manifest['models']['RUL_DIN']['hash']==hashlib.sha256(Path('../round-2/model.glb').read_bytes()).hexdigest()
assert 'RUL_BRIDGE' not in manifest['models']
def glb(path,accept):
 raw=path.read_bytes()
 n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n])
 def arr(i):
  a=d['accessors'][i]; b=d['bufferViews'][a['bufferView']]
  t=np.dtype({5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']])
  k={'SCALAR':1,'VEC3':3,'VEC2':2,'VEC4':4}[a['type']]
  return np.ndarray((a['count'],k),dtype=t,buffer=raw,offset=28+n+b.get('byteOffset',0)+a.get('byteOffset',0),strides=(b.get('byteStride',k*t.itemsize),t.itemsize))
 def walk(i,off):
  node=d['nodes'][i];name=node['name'];offset=off+node.get('translation',[0]*3)
  if accept(name) and 'mesh' in node:
   assert not set(node)&{'matrix','scale','rotation'}
   for pr in d['meshes'][node['mesh']]['primitives']:
    att={k:arr(v).astype(float) for k,v in pr['attributes'].items()}
    att['POSITION']+=offset
    assert pr.get('mode',4)==4
    yield name,att,(arr(pr['indices']) if 'indices' in pr else np.arange(len(att['POSITION']))).reshape(-1,3)
  for j in node.get('children',[]):yield from walk(j,offset)
 for i in d['scenes'][0]['nodes']:yield from walk(i,np.zeros(3))
def tr(p):
 return np.column_stack([((p[:,[0,2]]*[1,-1]+[155235,187849])-O)@R.T,p[:,1]+35])
def meshes(file,select):
 for name,attr,idx in glb(file,select):
  yield name,tr(attr['POSITION'])[idx]
def load():
 groups=[];names=[]
 for name,t in meshes(master,lambda n:n.startswith(('Terrain /','Paths /','Streets /')) and 'Datum' not in n):
  mask=(t[:,:,0].min(1)<45)&(t[:,:,0].max(1)>-40)&(t[:,:,1].max(1)>-125)&(t[:,:,1].min(1)<6)
  t=t[mask]
  groups.extend(t);names.extend([name]*len(t))
 return np.array(groups),np.array(names)
class Hits:
 def __init__(self,t,n):
  self.t=t;self.n=n
  self.lo=t[:,:,:2].min(1)-1e-7;self.hi=t[:,:,:2].max(1)+1e-7
 def __call__(self,q):
  k=np.nonzero(((self.lo<=q)&(self.hi>=q)).all(1))[0]
  if not len(k):return None,''
  d=self.t[k,:,:2]-q;w=d[:,:,0]*np.roll(d[:,:,1],-1,1)-d[:,:,1]*np.roll(d[:,:,0],-1,1)
  a=w.sum(1);valid=(abs(a)>1e-10)&((w.min(1)>-1e-7)|(w.max(1)<1e-7))
  if not valid.any():return None,''
  z=(np.roll(w[valid],-1,1)*self.t[k[valid],:,2]).sum(1)/a[valid]
  return float(z.max()),self.n[k[valid][z.argmax()]]
def write(path,fields,rows):
 with open(path,'w',newline='') as out:
  w=csv.writer(out);w.writerow(fields.split())
  for r in rows:w.writerow([round(float(a),6) if isinstance(a,(float,np.floating)) else a for a in r])
if __name__=='__main__':
 from controls import doors
 g,n=load();hit=Hits(g,n);print('terrain triangles',len(g))
 ar=np.load('.work/returns.npy');a=ar[ar[:,3]==2]
 pts=[]
 for r in read('../../round-6/4176-ground.csv'):
  p=(np.array([float(r['sample_E']),float(r['sample_N'])])-O)@R.T
  z,name=hit(p)
  pts.append([r['v1'],r['offset_m'],*p,*en(p),z,name,r['master_H'],r['near_H'],r['far_H']])
 write('approaches.csv','edge distance U V E N actual_H mesh round5_H near_lidar far_lidar',pts)
 for dist in ['1','3.5']:
  s=[b for b in pts if b[1]==dist]
  print(dist,len(s),sum(b[6]!=None for b in s),sum(bool(b[8])!=(b[6]!=None) for b in s),max(abs(b[6]-float(b[8])) for b in s if b[8] and b[6]))
 rows=[];land=[]
 for key,f in doors.items():
  for side,x in [('left',-f.span/2),('center',0),('right',f.span/2)]:
   for d in [0,.1,1,3.5,f.landing]:
    p=f.point(x,d);z,name=hit(p)
    ds=np.linalg.norm(a[:,:2]-p,axis=1)
    local=a[ds<1.5,2]
    row=[key,side,d,*p,*en(p),f.h,z,(f.h-z)*1000 if z!=None else None,name,ds.min(),a[ds.argmin(),2],len(local),np.median(local) if len(local) else None,'low']
    rows.append(row)
    if side=='center':print(key,d,'surface',z,name,'lidar',np.round(row[11:14],3),row[14])
  for side,x in [('left',-f.span/2-.86),('center',0),('right',f.span/2+.86)]:
   tie=f.point(x,f.landing);h,_=hit(tie);method='master'
   if h==None:
    ds=np.linalg.norm(a[:,:2]-tie,axis=1)
    h=np.median(a[ds<1.5,2]) if ds.min()<1.5 else None;method='local class 2' if h!=None else 'unknown'
   for d in [0,.1,1.6,f.landing*.72,f.landing]:
    p=f.point(x,d);z,name=hit(p)
    target=f.h if d<=1.6 else None if h==None else f.h+(h-f.h)*(d-1.6)/(f.landing-1.6)
    old=read('../round-2/landings.csv')[len(land)]
    assert old['entry']==key and old['axis']==side and abs(float(old['outward'])-d)<.00001
    target=float(old['trial_H']) if old['trial_H'] else None
    method='R2 '+old['tie_basis']
    land.append([key,side,d,*en(p),target,z,(target-z)*1000 if z!=None and target!=None else None,name,method,'low'])
 write('stations.csv','entry axis outward U V E N sill_H master_H sill_minus_master_mm mesh nearest_ground_m nearest_ground_H n1.5m median1.5m_H confidence',rows)
 write('landings.csv','entry axis outward E N trial_H master_H trial_minus_master_mm mesh tie_basis confidence',land)
