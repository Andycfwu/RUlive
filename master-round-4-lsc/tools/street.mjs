// Removable street furniture study. Local axes are right, up, toward the road.
import {Matrix4,BoxGeometry,CylinderGeometry,IcosahedronGeometry,Color} from 'three';
export function addStreetFurniture(doc,scene,setMesh,csv){
 const basis=new Matrix4().set(-.80618001,0,.59167034,119.54178576-1.35*.80618001,
   0,1,0,-35,-.59167034,0,-.80618001,161.40010929-1.35*.59167034,0,0,0,1);
 const colors={metal:0x36414a,scarlet:0xad2333,pot:0x999793,leaf:0x485a32,shadow:0x23282b};
 const mats={},parts={};
 let x,d,h;
 function put(g,k,a,b,c,yaw=0){
   const m=parts[k]??={POSITION:[],NORMAL:[],indices:[]};
   g.rotateY(yaw).translate(x+a,h+b,d+c).applyMatrix4(basis);
   const off=m.POSITION.length/3;
   for(const key of ['position','normal'])m[key.toUpperCase()].push(...g.attributes[key].array);
   for(const i of g.index?.array??Array.from({length:g.attributes.position.count},(_,j)=>j))m.indices.push(off+i);
 }
 const box=(k,a,b,c,w,u,v,yaw)=>put(new BoxGeometry(w,u,v),k,a,b,c,yaw);
 const drum=(k,b,r,s,u)=>put(new CylinderGeometry(r,s,u,20),k,0,b,0);
 const steel='metal',red='scarlet';
 for(const row of csv.trim().split(/\r?\n/).slice(1)){
   const [id,X,D,,, ,H]=row.split(',');
   const kind=id.split('_')[0]; x=+X;d=+D;h=+H;
   if(kind==='bench'){
     for(const a of [-.77,.77]){
       for(const c of [-.18,.18])box(steel,a,.203,c,.055,.45,.055);
       box(steel,a,.405,0,.064,.058,.50);
       box(steel,a,.637,-.22,.05,.46,.05);
       box(steel,a,.54,.18,.04,.21,.04);
       box(steel,a,.65,0,.054,.043,.42);
     }
     for(let j=0;j<8;j++)box(steel,0,.45,-.199+j*.057,1.96,.035,.043);
     for(let j=0;j<6;j++)box(steel,0,.539+.06*j,-.196,1.96,.043,.036);
   }else if(kind==='planter'){
     drum('pot',.29,.311,.19,.606);drum('pot',.567,.332,.332,.09);drum('shadow',.613,.29,.29,.01);
     for(let j=0;j<13;j++)put(new IcosahedronGeometry(1,0).scale(.086,.105+.04*Math.sin(j),.066),'leaf',
       .183*Math.sin(j*2.4),.666,.183*Math.cos(j*2.4),j);
   }else if(kind==='bin'){
     d=1.62; // handoff centers crowd the passage when rims are included
     drum('shadow',.409,.22,.22,.83);
     for(let j=0;j<24;j++){
       const t=Math.PI*j/12;
       box(steel,.226*Math.sin(t),.435,.226*Math.cos(t),.041,.784,.028,t);
     }
     drum(steel,.834,.255,.255,.07);drum('shadow',.871,.177,.177,.01);
   }else if(kind==='table'){
     drum(steel,.018,.223,.223,.045);drum(steel,.35,.053,.053,.70);drum(steel,.725,.32,.32,.05);
   }else if(kind==='chair'){
     const back=d<1?-1:1;
     for(const a of [-.18,.18]){
       for(const c of [-.164,.164])box(steel,a,.209,c,.026,.43,.026);
       box(steel,a,.586,back*.175,.022,.38,.022);
     }
     box(red,0,.428,0,.432,.035,.41);
     for(let j=0;j<4;j++)box(red,0,.605+.055*j,back*.191,.43,.046,.025);
   }else if(id==='red_box'){
     box(red,0,.463,0,.34,.934,.33);box(red,0,.928,0,.37,.055,.355);
     box('shadow',-.172,.768,0,.008,.09,.246);
   }else continue;
   const mesh=doc.createMesh(id);
   for(const [k,part] of Object.entries(parts)){
     mats[k]??=doc.createMaterial('4160 street '+k).setBaseColorFactor([...new Color(colors[k]).toArray(),1]).setMetallicFactor(0).setRoughnessFactor(.71);
     const prim=doc.createPrimitive().setMaterial(mats[k]);
     setMesh(prim,part);mesh.addPrimitive(prim);delete parts[k];
   }
   scene.addChild(doc.createNode('Furniture / 4160 '+id).setMesh(mesh).setExtras({layer:'Furniture',provisional:true}));
 }
}
