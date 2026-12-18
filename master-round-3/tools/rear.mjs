// Photo interpretation in master space. x increases to the right in each elevation.
// Reuse the original indexed meshes outside the work area. Keep all 11 Epic bays.
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {prune} from '@gltf-transform/functions';
import {Vector3,Color} from 'three';
import {readFileSync as read, writeFileSync as write} from 'node:fs';
import {createHash} from 'node:crypto';
import validator from 'gltf-validator';
import assert from 'node:assert/strict';
const sha=b=>createHash('sha256').update(b).digest('hex');
const raw=read('../modeling/apartments-b/round-3/candidate/model.glb');
assert.equal(sha(raw),'87695b3ee017e6f2401bf01a7a2858a58ae22c767ac36044b48573b89f5588ff');
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc=await io.readBinary(raw),root=doc.getRoot(),building=root.listScenes()[0].listChildren()[0];
const buffer=root.listBuffers()[0],mat=new Map(root.listMaterials().map(m=>[m.getName(),m]));
const ang=36.4*Math.PI/180,c=Math.cos(ang),s=Math.sin(ang);
const world=(u,v,h)=>[65+u*c+v*s,h-35,4+u*s-v*c];
const uvh=([x,h,z])=>[(x-65)*c+(z-4)*s,(x-65)*s-(z-4)*c,h+35];
const report={input:sha(raw),removed:{},elevations:{},checks:{}};
const masonry='RUL_B_RearAshlar',terra='RUL_B_Terra',metal='B_Cap',pearl='B_Door',seal='B_Gasket',dark='B_Shadow',glass='B_ResidentialGlass',reveal='RUL_B_Reveal',brick='B_BuffBrick',steel='RUL_B_Satin',opaque='B_Spandrel',grey='RUL_B_Louver';
const finish=(key,hex)=>mat.set(key,doc.createMaterial(key).setDoubleSided(true).setBaseColorFactor([...new Color(hex).toArray(),1]).setRoughnessFactor(.76).setMetallicFactor(0));
finish(terra,0xb57b65);
mat.set(masonry,mat.get('RUL_B_EntryStone').clone().setName(masonry).setBaseColorFactor([.40,.785,.995,1]));
const attr=(type,data)=>doc.createAccessor().setType(type).setArray(data).setBuffer(buffer);
const doorP=-17.90,doorC=-19.30;
const hinge=1.624255, outer=u=>54.659341+(u-hinge)*(u<hinge?.026298/47.119004:.043447/23.734382);
const inner=u=>39.206113-(u+19.327549)*.001749;
// Remove the flat parking elevation and its generic upper bays. The court cut
// stops at the first pier of the contractor's block. A single projecting window
// over the court entry replaces the corresponding small upper window.
for(const node of root.listNodes()){
 const name=node.getName(),court=name==='RUL_B_Court_Glazing';
 if(!court&&!['RUL_B_Mass_B_Upper_wings','RUL_B_Facade_B_Window_groups'].includes(name))continue;
 const offset=node.getWorldMatrix().slice(12,15);
 for(const prim of node.getMesh().listPrimitives()){
  const material=prim.getMaterial().getName();
  if(court&&material!=='Chalk')continue;
  const v=prim.getAttribute('POSITION'),i=prim.getIndices().getArray(),keep=[];
  const pts=Array.from({length:v.getCount()},(_,j)=>uvh(v.getElement(j,[]).map((k,l)=>k+offset[l])));
  for(let j=0;j<i.length;j+=3){
   const f=i.subarray(j,j+3),q=Array.from(f,k=>pts[k]);
   const remove=court?q.every(([u])=>u<=-2.2899):
    q.every(([,v])=>v>54.1&&v<54.85)||
    (material!==brick&&q.every(([u,v,h])=>u>-23.3&&u< -17.9&&v>38.8&&v<39.8&&h>42.15&&h<44.2));
   if(!remove)keep.push(...f);
  }
  if(keep.length===i.length)continue;
  assert(keep.length>0);
  report.removed[name+' / '+material]=(i.length-keep.length)/3;
  prim.setIndices(attr('SCALAR',new i.constructor(keep)));
  if(court){
    prim.setMaterial(mat.get(masonry));
    prim.setAttribute('TEXCOORD_0',attr('VEC2',new Float32Array(pts.flatMap(([u,,h])=>[(u-doorC)/2.44,1-(h-35.24)/2.44]))));
    const a=ang+Math.atan(.001749);
    prim.setAttribute('TANGENT',attr('VEC4',new Float32Array(pts.flatMap(()=>[Math.cos(a),0,Math.sin(a),-1]))));
  }
 }
}
assert.equal(report.removed['RUL_B_Court_Glazing / Chalk'],2);
assert.equal(report.removed['RUL_B_Facade_B_Window_groups / '+glass],256);
assert.equal(report.removed['RUL_B_Mass_B_Upper_wings / '+brick],760);

// The sightline in the court photo continues under the glazed link next to
// the cinema. Remove the old false end and its two solid backing walls only.
const blind=root.listNodes().find(n=>n.getName()==='RUL_B_Facade_B_Recess');
assert(blind);blind.dispose();
const wing=root.listNodes().find(n=>n.getName()==='RUL_B_Mass_B_Joyce_Kilmer');
const chalk=wing.getMesh().listPrimitives().find(p=>p.getMaterial().getName()==='Chalk');
const offset=wing.getWorldMatrix().slice(12,15);
const pi=chalk.getIndices().getArray(),pv=chalk.getAttribute('POSITION'),remain=[];
for(let j=0;j<pi.length;j+=3){
 const f=pi.subarray(j,j+3);
 const q=Array.from(f,k=>uvh(pv.getElement(k,[]).map((x,a)=>x+offset[a])));
 const cut=q.every(([u,v,h])=>h<40.7&&Math.abs(v-6.1)<.001&&u>=-23.501&&u<=-14.699)||
  q.every(([u,v,h])=>h<40.7&&v>9.75&&v<9.8&&u>=-23.161&&u<=-14.015);
 if(!cut)remain.push(...f);
}
assert.equal(pi.length-remain.length,12);
chalk.setIndices(attr('SCALAR',new pi.constructor(remain)));
report.removed['RUL_B_Mass_B_Joyce_Kilmer / Chalk']=4;
report.removed.RUL_B_Facade_B_Recess='Full end screen, within V 5.68–6.11';

function elevation(parking){
 const id=parking?'Parking':'Court',origin=parking?doorP:doorC,sign=parking?-1:1;
 const U=x=>origin+sign*x,V=parking?outer:inner;
 const lo=parking?origin-25.358637:-31.079-origin,hi=parking?origin+45.494749:-2.29-origin;
 const data=report.elevations[id]={origin,wallV:V(origin),bounds:[lo,hi],windows:[],service:[],upper:[]};
 const batches=new Map(),lip=parking?35.033:35.092;
 function point([x,z,d]){return new Vector3(...world(U(x),V(U(x))-sign*d,z))}
 function quad(key,...coords){
   const pts=coords.map(point), e=pts[1].clone().sub(pts[0]), f=pts[3].clone().sub(pts[0]);
   const n=e.clone().cross(f).normalize();
   if(!batches.has(key))batches.set(key,{p:[],n:[],uv:[],t:[],i:[]});
   const b=batches.get(key),k=b.p.length/3;
   for(let j=0;j<4;j++){
     b.p.push(...pts[j].toArray());b.n.push(...n.toArray());
     if(key===brick||key===masonry){
       const [x,z]=coords[j];
       b.uv.push(key===brick?sign*U(x)/3.12:x/2.44,1-(z-(key===brick?40.53:35.24))/(key===brick?3.2:2.44));
       b.t.push(...e.clone().normalize().toArray(),-1);
     }
   }
   b.i.push(k,k+1,k+2,k,k+2,k+3);
 }
 const face=(m,l,r,a,b,d=0)=>{
   if(r-l<1e-6||b-a<1e-6)return;
   if(parking&&(m===masonry||m===brick)&&l<origin-hinge&&r>origin-hinge){
     face(m,l,origin-hinge,a,b,d);face(m,origin-hinge,r,a,b,d);return;
   }
   quad(m,[l,a,d],[r,a,d],[r,b,d],[l,b,d]);
 };
 function returns(m,l,r,a,b,front,back){
   const p=[[l,a],[r,a],[r,b],[l,b]];
   for(let i=0;i<4;i++){
     const x=p[i],y=p[(i+1)%4];
     quad(m,[...x,front],[...y,front],[...y,back],[...x,back]);
   }
 }
 function solid(m,l,r,a,b,d,back){
   face(m,l,r,a,b,d);returns(m,l,r,a,b,back,d);
   quad(m,[l,b,back],[r,b,back],[r,a,back],[l,a,back]);
 }
 // Opening returns, tinted glass and a separate shadow liner.
 function cut(l,r,a,b,d=0,depth=.116,glazed=true){
   returns(reveal,l,r,a,b,d,d-depth-.20);
   face(dark,l,r,a,b,d-depth-.196);
   if(glazed)face(glass,l,r,a,b,d-depth);
 }
 function frame(l,r,a,b,cols,rows,d=0,w=.055){
   for(const x of [l+w/2,...cols,r-w/2]){
     face(seal,x-w*.64,x+w*.64,a,b,d-.083);
     face(metal,x-w/2,x+w/2,a,b,d-.047);
     for(const edge of [x-w/2,x+w/2])quad(steel,[edge,a,d-.047],[edge,b,d-.047],[edge,b,d-.125],[edge,a,d-.125]);
   }
   for(const z of [a+w/2,...rows,b-w/2]){
     face(seal,l,r,z-w*.66,z+w*.66,d-.085);
     face(metal,l,r,z-w/2,z+w/2,d-.043);
   }
 }
 function trim(l,r,a,b,cols,rows,d=0){
   cut(l,r,a,b,d);frame(l,r,a,b,cols,rows,d);
   solid(metal,l-.025,r+.025,a-.055,a+.012,d+.054,d-.135);
 }
 function pier(l,r,a=30,b=40.69){
   face(masonry,l,r,a,b);
   if(a===30)face('RUL_B_Plinth',l,r,34.76,35.27,.012);
 }
 function entrance(){
   const side=parking?2.99:2.08,w=1.74,head=lip+2.50,top=parking?38.393:38.46;
   data.main={lip,head,top,canopyWidth:parking?6.82:4.66,projection:parking?1.56:1.14};
   if(parking){
     for(const [l,r] of [[-side,-2.4],[2.4,side]])face(terra,l,r,30,40.69);
     for(const [l,r] of [[-2.4,-w],[w,2.4]]){
       solid(pearl,l,r,34.85,head,.022,-.27);
       face(steel,l,r,lip+1.23,lip+1.247,.026);
     }
     trim(-2.4,2.4,top,40.69,[-1.46,-.24,.22,1.46],[38.89]);
   }else{
     face(terra,-3.39,-side,30,40.69);
     solid(pearl,-side,-w,34.85,40.69,.036,-.28);
     for(let z=lip+.62;z<40.65;z+=.62)face(steel,-side,-w,z,z+.014,.04);
     pier(w,side);
     trim(-w,w,top,40.69,[-.74,.74],[38.99]);
   }
   const half=data.main.canopyWidth/2,proj=data.main.projection;
   solid(steel,-half+.22,half-.22,head,top-.32,proj-.15,-.20);
   solid(pearl,-half+.08,half-.08,top-.41,top-.11,proj,-.045);
   solid(metal,-half,half,top-.125,top,proj+.062,-.096);
   face(steel,-half+.08,half-.08,top-.226,top-.212,proj+.004);
   face(pearl,-half+.22,half-.22,head+.02,top-.409,proj-.146);
   face(steel,-.011,.011,head+.02,top-.409,proj-.144);
   for(const x of [-half*.88,0,half*.88])face(steel,x-.009,x+.009,top-.405,top-.13,proj+.005);
   cut(-w,w,lip,head,0,.257,false);
   face('B_ShopGlass',-w,w,lip+.025,head,-.254);
   for(const x of [-w+.04,-.945,.945,w-.04])solid(pearl,x-.041,x+.041,lip,head,-.156,-.29);
   solid(pearl,-w,w,head-.09,head,-.142,-.29);
   const leafH=lip+2.28;
   solid(steel,-.92,.92,leafH,leafH+.05,-.16,-.285);
   for(const side of [-1,1]){
     const l=side===1?.012:-.903,r=side===1?.903:-.012;
     for(const x of [l+.054,r-.054])solid(pearl,x-.054,x+.054,lip+.01,leafH,-.119,-.273);
     for(const [a,b] of [[lip+.01,lip+.235],[lip+.93,lip+.973],[leafH-.134,leafH]])solid(pearl,l+.108,r-.108,a,b,-.122,-.269);
     const x=side*.105;
     solid(steel,x-.017,x+.017,lip+.854,lip+1.202,-.033,-.067);
     for(const h of [.88,1.162])solid(steel,x-.015,x+.015,lip+h,lip+h+.025,-.047,-.122);
     face(metal,...(side<0?[-w,-.944]:[.944,w]),lip,lip+.045,-.132);
   }
   solid(steel,-w,w,lip-.125,lip,.127,-.46);
 }
 // Photo 1. The base of the brick is H 40.69. Approx. 61 px/m at the entry.
 // Perspective correction makes the right-hand corner meet the footprint.
 const px=p=>(p-1944)/(60.8+.00255*(p-1944));
 const bays=parking?[
   [73,149],[177,246],[333,394,'single'],[485,556],[586,654],[743,816],[868,945],[988,1057],
   [1175,1278,'pair'],[1330,1432,'pair'],[1498,1575],[1612,1690,'single'],
   [2219,2304],[2344,2430],[2554,2646],[2681,2818,'pair'],[2866,3004,'pair'],[3040,3134],[3544,3646]
 ].map(([l,r,k])=>[px(l),px(r),k]):
 [[-7.91,-6.57],[-5.58,-4.66,'louver'],[4.03,5.38],[6.88,8.25]];
 let prev=lo;
 for(const [l,r,kind] of [...bays,[parking?-2.99:-3.39,parking?2.99:2.08,'primary']].sort((a,b)=>a[0]-b[0])){
   assert(l>=prev&&r<=hi);pier(prev,l);prev=r;
   if(kind==='primary'){entrance();continue}
   if(kind==='louver'){
     pier(l,r,30,39.1);cut(l,r,39.1,40.69,0,.12,false);
     for(let z=39.15;z<40.66;z+=.109)solid(grey,l,r,z,z+.037,-.02,-.14);
     continue;
   }
   const u=U((l+r)/2), a=parking?(u< -38?35.81:u< -26?35.58:u>1?35.96:35.43):(l>6?35.98:35.44);
   const mid=(l+r)/2;
   if(kind){
     const bottom=JSON.parse(read('rear/service.json'))[data.service.length];
     const h=bottom+2.27;
     data.service.push({u,kind,bottom,width:r-l});
     pier(l,r,30,bottom-.075);cut(l,r,bottom,h,0,.128,false);
     solid(steel,l,r,bottom-.115,bottom,.13,-.2);
     const end=kind==='single'&&r-l>1.15?r-.32:r;
     face(grey,l+.033,end-.033,bottom,h-.04,-.078);
     if(end<r){face(glass,end,r,bottom,h,-.132);face(metal,end-.035,end+.025,bottom,h,-.049)}
     if(kind==='pair')face(seal,mid-.012,mid+.012,bottom,h,-.067);
     const handle=kind==='pair'?mid+.09:end-.14;
     solid(steel,handle-.066,handle+.066,bottom+1,bottom+1.034,-.015,-.09);
     trim(l,r,h,40.69,[mid],[38.92,39.44]);
   }else{
     data.windows.push({u,width:r-l,sill:a});
     pier(l,r,30,a);
     trim(l,r,a,40.69,[l+(r-l)*(data.windows.length%2?.32:.68)],[a+.41,37.42,38.42,38.89]);
     face(opaque,l+.04,r-.04,37.44,38.39,-.105);
   }
 }
 pier(prev,hi);
 if(parking){
   // Generic spacing survives at the far left outside the screenshot.
   const rows=Array.from({length:6},(_,i)=>[42.255+3.22*i,44.035+3.22*i]);
   const runs=[[-42.47,-40.65],[-38.73,-37.62],[-35.69,-33.87],
    ...[[110,166],[237,298],[481,541],[604,665],[766,825],[858,919],[1019,1124],[1227,1289],[1324,1388],[1514,1579],[1614,1679],[2227,2299],[2335,2412],[2559,2633],[2672,2752],[2911,2993],[3031,3112],[3530,3705]].map(([l,r])=>[px(l),px(r)]),
    [-2.99,2.99]].sort((a,b)=>a[0]-b[0]);
   face(brick,lo,hi,40.69,42.255);face(brick,lo,hi,60.135,61.545);
   let last=lo;
   for(const [l,r] of runs){
     assert(l>=last&&r<=hi);face(brick,last,l,42.255,60.135);last=r;
     data.upper.push([l,r]);
     if(l===-2.99){
       face(terra,l,-2.4,42.255,60.135);face(terra,2.4,r,42.255,60.135);
       for(const [i,[a,b]] of rows.entries()){
         const top=i===5?b:a+3.22;
         trim(-2.4,2.4,a,top,[-1.46,-.24,.22,1.46],[a+.36,a+Math.min(2.08,top-a-.14)]);
         for(const [left,right] of [[-2.33,-1.51],[1.51,2.33]])face(seal,left,right,a+.077,a+.26,-.101);
         if(i!==5){
           face(opaque,-2.4,2.4,top-.44,top-.064,-.102);
           solid(steel,-2.43,2.43,top-.19,top-.097,.144,-.062);
         }
       }
       continue;
     }
     for(const [i,[a,b]] of rows.entries()){
       if(i<5)face(brick,l,r,b,a+3.22);
       const w=r-l,wide=w>1.46,x=l+w*(data.upper.length%2?.35:.65);
       const col=wide?[l+.32*w,l+.67*w]:[x];
       cut(l,r,a,b);
       frame(l,r,a,b,col,[],0,.06);
       const left=wide||x>l+.5*w?l:x, right=wide||x<l+.5*w?r:x;
       face(metal,left,right,a+.299,a+.365,-.038);
       face(metal,l-.032,r+.032,a-.047,a+.01,.051);
       quad(metal,[l-.032,a+.01,.051],[r+.032,a+.01,.051],[r+.032,a+.01,-.127],[l-.032,a+.01,-.127]);
       const seed=(i*17+data.upper.length*29)%13;
       if(seed<6)face(seed<3?'B_Blind':'B_Linen',l+.04,r-.04,a+.35+seed*.217,b-.025,-.20);
     }
   }
   face(brick,last,hi,42.255,60.135);
 }else{
   // The covered route is separate from both entrance doors. Street-frame
   // geometry is converted into the local coordinates used by this batch.
   const xyz=([u,v,h])=>[u-origin,h,inner(u)-v];
   const plane=(m,...pts)=>quad(m,...pts.map(xyz));
   const back=u=>9.760231+(u+23.160454)*.0039526;
   const l=-22.32,r=-15.96,low=34.8,head=39.01;
   const panel=(m,a,b,z,t,v)=>plane(m,[a,v(a),z],[b,v(b),z],[b,v(b),t],[a,v(a),t]);
   const front=()=>6.1;
   panel(terra,-23.5,l,30,40.69,front);
   panel(terra,r,-14.7,30,40.69,front);
   panel(terra,l,r,head,40.69,front);
   panel(masonry,-23.160454,l,30,40.69,back);
   panel(masonry,r,-14.01583,30,40.69,back);
   panel(masonry,l,r,head,40.69,back);
   panel(pearl,l-.11,r+.11,head,head+.34,()=>6.01);
   for(let i=0;i<=6;i++){
     const u=l+(r-l)*i/6;
     panel(steel,u-.009,u+.009,head,head+.34,()=>6.006);
   }
   for(let j=0;j<3;j++){
     const a=l+(r-l)*j/3,b=a+(r-l)/3;
     plane('Soffit',[a,6.01,head],[a,back(a),head],[b,back(b),head],[b,6.01,head]);
     plane(seal,[a,6.01,head-.004],[a,back(a),head-.004],[a+.015,back(a),head-.004],[a+.015,6.01,head-.004]);
     for(const v of [6.58,8.02,9.28]){
       const u=(a+b)/2,rad=.074;
       plane('B_Lamp',[u-rad,v-rad,head-.015],[u-rad,v+rad,head-.015],[u+rad,v+rad,head-.015],[u+rad,v-rad,head-.015]);
     }
   }
   for(const [u,f] of [[l,1],[r,-1]]){
     const side=(m,a,b,z,t,d=0)=>plane(m,[u+f*d,a,z],[u+f*d,b,z],[u+f*d,b,t],[u+f*d,a,t]);
     side(terra,6.1,6.42,30,head);
     side(terra,8.94,back(u),30,head);
     side(terra,6.42,8.94,38.34,head);
     side(dark,6.41,8.95,low,38.35,-.085);
     side('B_ShopGlass',6.42,8.94,low,38.34,-.024);
     for(const x of [6.42,6.92,7.59,8.3,8.94])side(metal,x-.037,x+.037,low,38.34,.006);
     for(const z of [36.2,37.51,38.3])side(metal,6.41,8.95,z-.035,z+.035,.01);
     for(const x of [7.49,7.69])side(steel,x-.018,x+.018,35.88,36.37,.073);
     side('RUL_B_Plinth',6.11,6.42,34.75,35.32,.012);
     side('RUL_B_Plinth',8.94,back(u),34.75,35.32,.012);
   }

   // The photograph only establishes the lower portion of the next tier.
   face(brick,-3.87,-2.02,42.25,44.04,.005);
   solid(terra,-3.39,-2.08,42.214,44.067,.08,-.034);
   solid(pearl,-2.08,-1.74,42.214,44.067,.093,-.034);
   solid(reveal,-1.74,1.74,42.214,44.067,.028,-.09);
   face(glass,-1.74,1.74,42.255,44.035,.071);
   frame(-1.74,1.74,42.255,44.035,[-.74,.74],[],.175);
   solid(metal,-1.78,1.78,42.195,42.262,.19,-.012);
 }
 const name='RUL_B_Rear_'+id,mesh=doc.createMesh(name);
 for(const [m,b] of batches){
   assert(mat.has(m),m);
   const prim=doc.createPrimitive().setMaterial(mat.get(m))
    .setAttribute('POSITION',attr('VEC3',new Float32Array(b.p)))
    .setAttribute('NORMAL',attr('VEC3',new Float32Array(b.n)))
    .setIndices(attr('SCALAR',new Uint16Array(b.i)));
   if(b.uv.length){
     prim.setAttribute('TEXCOORD_0',attr('VEC2',new Float32Array(b.uv)));
     prim.setAttribute('TANGENT',attr('VEC4',new Float32Array(b.t)));
   }
   assert(b.p.length/3<65536);
   mesh.addPrimitive(prim);
 }
 building.addChild(doc.createNode(name).setMesh(mesh).setExtras({evidence:'Photo estimate. See master-round-3/rear/README.md'}));
}
elevation(true);elevation(false);
await doc.transform(prune());
const bytes=await io.writeBinary(doc);
const validation=await validator.validateBytes(bytes);
console.log('B',bytes.length,validation.info.totalTriangleCount,validation.issues.messages.slice(0,2));
assert.equal(validation.issues.numErrors+validation.issues.numWarnings,0);
assert(validation.info.totalTriangleCount<=100000&&bytes.length<=10485760);
report.sha256=sha(bytes);report.bytes=bytes.length;report.triangles=validation.info.totalTriangleCount;report.issues=validation.issues;
write('rear/model.glb',bytes);
write('rear/geometry.json',JSON.stringify(report,null,2)+'\n');
console.log(report.sha256,report.elevations.Parking.service);
