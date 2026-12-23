const fs=require('fs'),crypto=require('crypto'),assert=require('assert')
const read=f=>fs.readFileSync(f),sha=b=>crypto.createHash('sha256').update(b).digest('hex')
const base='../master-busch-realism/out/',dir='out/'
const raw=read(base+'manifest.json'),prior=sha(raw),man=JSON.parse(raw)
assert.equal(prior,'ff2fd4878fb226788dcc41d084eb34a826d1a1aced06d6eec2e6dd2b6f95a590')
const model=read('cache/optimized.glb'),digest=sha(model),path='assets/'+digest+'.glb'
fs.writeFileSync(dir+path,model)
man.comparison=man.assets.filter(a=>a.id==='building:3834')
man.assets=man.assets.map(a=>a.source==='BSC'?{...a,path,sha256:digest,bytes:model.length,studio:true}:a)
const sources=['optimize.py','studio.py','bake.py','planting.py','materials.py','src/pilot.js','src/view.js','src/reflection.js','exchange.cjs','Busch-3834.blend']
const provenance=JSON.parse(read(base+'provenance.json'))
provenance.revision2=provenance.pilot;delete provenance.pilot
provenance.blender={prior,digest,sources:Object.fromEntries(sources.filter(f=>fs.existsSync(f)).map(f=>[f,sha(read(f))]))}
fs.writeFileSync(dir+'provenance.json',JSON.stringify(provenance))
const runtime=JSON.parse(read(base+'runtime.json'))
function world([u,v,h]){return [-1676.523-.39*u+.920815*v,h-35,220.472-.920815*u-.39*v]}
const shots=[['Entrance detail',[8.95,-4.92,34.32],[3.15,-10.5,34.71],56],['Terrace planting',[-14.5,-11.23,33.8],[-6.9,-10.02,33.46],56],['Café tables',[-11.02,-18.35,33.8],[-4.14,-14.13,33.55],68]]
for(const [name,p,t,fov] of shots)runtime.places['3834'].views.push([name,world(p),world(t),fov])
fs.writeFileSync(dir+'runtime.json',JSON.stringify(runtime))
require('./src/bundle.cjs')
for(const f of ['style.css','view.js','index.html','catalog.js'])fs.copyFileSync('cache/'+f,dir+f)
for(const f in man.files)man.files[f]=sha(read(dir+f))
man.version='blender-'+sha(JSON.stringify(man)).slice(0,16)
fs.writeFileSync(dir+'manifest.json',JSON.stringify(man))
console.log(man.version,model.length)
