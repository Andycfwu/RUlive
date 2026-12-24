const fs=require('fs'),cp=require('child_process'),sha=b=>require('crypto').createHash('sha256').update(b).digest('hex'),read=fs.readFileSync,hash=p=>sha(read(p))
process.chdir(__dirname)
cp.execFileSync('../phase-2/build/env/bin/python',['-B','assemble.py'],{stdio:'inherit'})
const base='../master-round-12-5/',r=JSON.parse(read(base+'proof/master.json')),baseline=hash('manifest.json')
if(!hash(base+'proof/master.json').startsWith('b53a32eb76ae'))throw Error('baseline')
const f='modules/APP/scene.mjs'
fs.writeFileSync(f,read(base+f,'utf8').replace(r.baseline,baseline))
require('./engine/bundle.cjs')
const files={}
for(const name of Object.keys(r.files)){
 if(name.startsWith('modules/MAP/map/'))continue
 files[name]=hash(name)
 if(![f,'cache/view.js'].includes(name)&&files[name]!==r.files[name])throw Error(name)
}
const variants=require('./proof/variants.json')
for(const a of [...require('./manifest.json').assets,...require('./manifest.json').comparison]){
 if(hash((variants[a.sha256]?'':'../master-round-11-5/out/')+a.path)!==a.sha256)throw Error(a.id)
}
const receipt={baseline,files,variants,server:hash('server.cjs'),maps:r.maps,mobile:r.mobile,landmarks:r.landmarks,pins:require('./proof/peers.json'),parent:hash(base+'proof/master.json'),repairs:hash('proof/repairs.json')}
fs.writeFileSync('proof/master.tmp',JSON.stringify(receipt,null,2));fs.renameSync('proof/master.tmp','proof/master.json')
console.log('Round 13.5',hash('proof/master.json').slice(0,12))
