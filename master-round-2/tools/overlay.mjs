// Keep GIS diagnostics separate from the building export.
import {NodeIO} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const io=new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc=await io.read('../master/assets/footprints.glb'),root=doc.getRoot();
const faces=JSON.parse(readFileSync('build/center-outline.json'));
const attr=(type,v)=>doc.createAccessor().setType(type).setBuffer(root.listBuffers()[0]).setArray(v);
const prim=doc.createPrimitive()
 .setAttribute('POSITION',attr('VEC3',new Float32Array(faces.flat())))
 .setAttribute('NORMAL',attr('VEC3',new Float32Array(faces.flatMap(()=>[0,1,0]))))
 .setIndices(attr('SCALAR',Uint16Array.from(faces.keys())))
 .setMaterial(root.listMaterials().find(m=>m.getName()==='Print'));
const overlay=doc.createNode('Footprints / Student Center').setExtras({layer:'Footprints',rutgers_id:'4160'})
 .setMesh(doc.createMesh('Rutgers 4160').addPrimitive(prim));
root.listScenes()[0].addChild(overlay);
assert.equal(root.listScenes()[0].listChildren().length,5);
await io.write('assets/footprints.glb',doc);
