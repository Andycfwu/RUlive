import * as T from "three";
import {deinterleaveGeometry, mergeGeometries} from "three/addons/utils/BufferGeometryUtils.js";

// Combine repeated opaque materials per building for the viewer only. The portable
// GLB retains every source object, transform, semantic tag and material slot.
export function batchFacades(model) {
  model.updateMatrixWorld(true);
  let saved = 0;
  for (const root of model.children.filter(o=>["A","C"].includes(o.userData.building))) {
    const batches = new Map(), inv=root.matrixWorld.clone().invert();
    root.traverse(o=>{
      if(!o.isMesh || o.material.transparent || o.children.length) return;
      const key=[o.material.uuid,!!o.geometry.index,...Object.keys(o.geometry.attributes).sort()].join("/");
      if(!batches.has(key)) batches.set(key,[]);
      batches.get(key).push(o);
    });
    for(const items of batches.values()){
      if(items.length<2)continue;
      const geometry=mergeGeometries(items.map(m=>{
        const copy=m.geometry.clone();
        deinterleaveGeometry(copy);
        return copy.applyMatrix4(inv.clone().multiply(m.matrixWorld));
      }));
      if(!geometry) continue;
      const batch=new T.Mesh(geometry,items[0].material);
      batch.name=items[0].material.name+"-combined";
      items.forEach(m=>m.removeFromParent());
      root.add(batch);
      saved+=items.length-1;
    }
  }
  return saved;
}

// A single filtered environment for opaque glass and metal. Use the sky and
// muted treeline as a lighting approximation. B keeps its planar reflections.
export function campusLight(model) {
  const width=512,height=256,rgba=new Uint8Array(width*height*4);
  const horizon=new T.Color(0xe6ecf1),sky=new T.Color(0x75add9);
  const walk=new T.Color(0xc8bfb1),green=new T.Color(0x556957),col=new T.Color();
  for(let y=0;y<height;y++) for(let x=0;x<width;x++){
    const az=x/width*Math.PI*2, t=Math.sin(((y+.5)/height-.5)*Math.PI);
    const hill=.013+.054*Math.cos(az*4)+.032*Math.sin(az*11)+.018*Math.cos(az*24);
    const light=.84+.14*Math.sin(az*3)+.02*Math.sin(az*7);
    col.copy(walk).multiplyScalar(.68).lerp(green,T.MathUtils.smoothstep(t,-.31,-.09));
    col.lerp(horizon,T.MathUtils.smoothstep(t,hill-.01,hill+.015));
    col.lerp(sky,T.MathUtils.smoothstep(t,.11,.66)).multiplyScalar(light);
    const k=4*(y*width+x);
    rgba.set([col.r*255,col.g*255,col.b*255,255],k);
  }
  const env=new T.DataTexture(rgba,width,height);
  env.mapping=T.EquirectangularReflectionMapping;
  env.needsUpdate=true;
  const materials=new Map();
  model.traverse(o=>{
    if(!o.isMesh)return;
    const m=o.material;
    if(!/^RUL_(A|C|LSC)_/.test(m.name))return;
    const glass=/Glass|Blue|Door|Frit|Light|Smoke|Sky|Pale|Glaz|Pane/.test(m.name)&&m.roughness<.37;
    if(glass || (m.metalness>.25 && !m.metalnessMap)){
      m.envMap=env;
      materials.set(m,glass?1.42:.84);
    }
  });
  return on=>{for(const [m,k] of materials)m.envMapIntensity=on?k:0;};
}
