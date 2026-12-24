"""Master preview repairs only. World coordinates, no transform or access changes."""
from meshdata import *
import csv,struct
sys.path.insert(0,str(W/'r10-ground/modeling/round-10/work/GEO/out'))
from sample import sample
contacts=list(csv.DictReader(open(A['LIV']/'v6/contacts.csv')))
def ground(x,z):
 return [sample(155235+float(x),187849-float(z),l)['H'] for l in [0,1]]
def packed(j,buf):
 buf.extend(b'\0'*(-len(buf)%4));j['buffers'][0]['byteLength']=len(buf)
 js=json.dumps(j,separators=(',',':'),allow_nan=False).encode();js+=b' '*(-len(js)%4)
 return struct.pack('<4sIII4s',b'glTF',2,28+len(js)+len(buf),len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf
def foundations(i,l,b,log):
 # Equalize buried skirt corners against the close model. Leave visible walls,
 # walk surfaces, slab tops, grade contacts and protected terrain unmodified.
 j,buf,_=parse(b);buf=bytearray(buf);edits=[]
 for mesh in j['meshes']:
  for p in mesh['primitives']:
   k=p['attributes']['POSITION'];a=j['accessors'][k];v=j['bufferViews'][a['bufferView']]
   assert a['componentType']==5126
   verts=np.ndarray((a['count'],3),dtype='<f4',buffer=buf,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',12),4))
   if i=='3749':
    # Only trim fin extensions, whose original bottom was below the envelope.
    ymin=min(t[:,:,1].min() for t,_,_ in triangles(base[i,1].read_bytes()))
    mask=verts[:,1]<ymin-.0001
    if mask.any():
     low=np.unique(verts[mask],axis=0);grades=np.array([ground(x,z) for x,y,z in low])
     assert grades.min()>35+ymin+.1 and np.ptp(low[:,1])<.0001
     edits.append(dict(points=len(low),previous=float(low[0,1])+35,H=ymin+35,minGround=float(grades.min()),maxGround=float(grades.max())))
     verts[mask,1]=ymin
   elif l==0:
    for r in contacts:
     if r['id']!=i:continue
     x,z=float(r['E'])-155235,187849-float(r['N']);h,H=float(r['farH']),float(r['midH'])
     mask=np.linalg.norm(verts-[x,h-35,z],axis=1)<.001
     if not mask.any():continue
     grades=ground(x,z);assert min(grades)>max(h,H)+.10
     edits.append(dict(E=x+155235,N=187849-z,previous=h,H=H,ground=grades))
     verts[mask,1]=H-35
   a.update(min=verts.min(0).tolist(),max=verts.max(0).tolist())
 if not edits:return b
 log.append(dict(id=i,lod=l,contacts=edits))
 return packed(j,buf)
# Segment numbers in the pinned 12.5 L1 boundary. Use its facade repeat count
# only on untreated returns. Retain producer doors and authored window bays.
runs={'3123':[0,2,3,4],'6024':[7,9,10,11,12,13],'3880':[44,45,47,48,49,50,52],'4140':[239,240,244,245,252,253]}
def facades(i,l,b,log):
 j,bin,_=parse(b);buf=bytearray(bin);pos=[];norm=[];rgb=[];idx=[];summary=[]
 assert len(j['nodes'])==len(j['meshes'])==1
 for k,(a,c,n,w,tris) in enumerate(walls(i)):
  if k not in runs[i]:continue
  u=(c-a)/w
  def point(x,h,d):
   X,Z=a+u*x+n*d;return [X,h,Z]
  def panel(left,right,bot,top,d,color):
   if left>=right or bot>=top:return
   m=len(pos);p=[point(x,y,d) for x,y in ((left,bot),(right,bot),(right,top),(left,top))]
   N=[n[0],0,n[1]]
   if np.dot(np.cross(np.subtract(p[1],p[0]),np.subtract(p[2],p[0])),N)<0:p.reverse()
   pos.extend(p);norm.extend([N]*4)
   rgb.extend([[round(255*((int(color[s:s+2],16)/255+.055)/1.055)**2.4) for s in [0,2,4]]+[255]]*4)
   idx.extend([m,m+1,m+2,m,m+2,m+3])
  repeat=round(max(float(max(t[:,0])) for _,t in tris));assert repeat>=1
  if i=='4140':
   floors=3 if k in [239,240,244,253] else 1
   lo,hi=1.78,11.55 if floors==3 else 3.87
   count=round(w/3.1);span=min(2.58,w/count-.42);trim='c4b8a7'
  elif i=='3123':
   floors=1;lo,hi=-15.04,-12.02;count=repeat;span=min(w/count*.72,4.2);trim='c6c7c3'
   panel(.02,w-.02,-11.94,-11.55,.025,'a44940')
   panel(.02,w-.02,-11.55,-11.43,.03,trim)
  elif i=='6024':
   floors=2;lo,hi=2.60,11.18;count=repeat*2;span=min(w/count*.59,1.86);trim='e0d6bd'
   panel(.02,w-.02,11.26,11.59,.025,trim)
   panel(.02,w-.02,3.03,3.21,.025,'82796c')
  else:
   floors=1;lo,hi=-2.78,1.29;count=max(1,round(w/3.05));span=min(2.5,w/count*.69);trim='847668'
   panel(.02,w-.02,1.59,1.81,.028,'615950')
  summary.append(dict(segment=k,length=round(w,2),baselineRepeats=repeat,bays=count,levels=floors))
  for col in range(count):
   x=w*(col+.5)/count;left=x-span/2;right=x+span/2
   grade=max(max(ground(*(a+u*d+n*.10))) for d in np.linspace(left,right,5))-35
   for row in range(floors):
    step=(hi-lo)/floors;bottom=lo+step*(row+.20);top=lo+step*(row+.83)
    if i=='3123' and grade < -17.2:bottom-=1.28
    bottom=max(bottom,grade+.31)
    assert top-bottom>.55, (i,k,grade,bottom,top)
    if i=='4140':panel(left,right,lo+step*row,lo+step*(row+1),.018,'b8aa99')
    panel(left,right,bottom-.09,top+.08,.032,'302f2e')
    panel(left+.09,right-.09,bottom,top,.043,'314755' if (row+col)%3 else '3c5361')
    panel(left+.09,right-.09,bottom+.62*(top-bottom),top,.052,'577282')
    if l:
     panel(left+.04,right-.04,bottom+.62*(top-bottom)-.04,bottom+.62*(top-bottom)+.036,.064,trim)
     for v in ([x-span/6,x+span/6] if span>2 else [x]):panel(v-.036,v+.036,bottom,top,.068,trim)
     panel(left-.055,right+.055,bottom-.16,bottom-.054,.078,trim)
 assert len(summary)==len(runs[i])
 def add(data,typ,dt='f',ct=5126):
  arr=np.asarray(data,dtype=dt);buf.extend(b'\0'*(-len(buf)%4))
  v=len(j['bufferViews']);j['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=arr.nbytes,target=34963 if typ=='SCALAR' else 34962));buf.extend(arr.tobytes())
  acc=dict(type=typ,componentType=ct,count=len(data),bufferView=v)
  if data is pos:acc.update(min=arr.min(0).tolist(),max=arr.max(0).tolist())
  if ct==5121:acc['normalized']=True
  j['accessors'].append(acc);return len(j['accessors'])-1
 mat=len(j['materials']);j['materials'].append(dict(name='Inferred return treatment',pbrMetallicRoughness=dict(metallicFactor=.05,roughnessFactor=.58)))
 j['meshes'][0]['primitives'].append(dict(attributes=dict(POSITION=add(pos,'VEC3'),NORMAL=add(norm,'VEC3'),COLOR_0=add(rgb,'VEC4','B',5121)),indices=add(idx,'SCALAR','H',5123),material=mat,extras=dict(confidence='inferred',openingsVerified=False)))
 log.append(dict(id=i,lod=l,returns=summary,triangles=len(idx)//3))
 return packed(j,buf)
