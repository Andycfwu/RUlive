// Render supplemental cameras with the existing master viewer, without touching the bundle.
import {chromium} from 'playwright-core';
import {build} from 'esbuild';
import {readFileSync as read,writeFileSync as write,mkdirSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('..',import.meta.url)));
mkdirSync('audit/views',{recursive:true});
mkdirSync('build',{recursive:true});
const cameras=JSON.parse(read('tools/extra.json'));
const before=process.argv[2]==='before';
const dest=before?'baseline':'views';
mkdirSync('audit/'+dest,{recursive:true});
const diagnostic = `
window.probe = async ([key,shot]) => {
 const lsc=key.startsWith('LSC');
 const pt = ([u,v,h]) => lsc? new THREE.Vector3(29.327069+.809017*u+.587785*v,h-35,217.628071+.587785*u-.809017*v): streetPoint(u,v,h);
 const target=typeof shot==="string"?views.shots[shot]:{eye:pt(shot[0]).toArray(),target:pt(shot[1]).toArray(),lens:shot[2]};
 camera.position.copy(vec(target.eye));
 controls.target.copy(vec(target.target));
 camera.fov = lsc?shot[2]:THREE.MathUtils.radToDeg(2*Math.atan(18/(target.lens*camera.aspect)));
 camera.updateProjectionMatrix();
 // Match upward-looking source cameras even when the normal orbit UI limits pitch.
 controls.maxPolarAngle=Math.PI;
 controls.update();schedule();
 await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
 return {eye:camera.position.toArray(),target:controls.target.toArray(),fov:camera.fov,mainPassCalls:renderer.info.render.calls,mainPassTriangles:renderer.info.render.triangles};
};`;
const compiled=await build({stdin:{contents:read('review/main.js','utf8')+diagnostic,resolveDir:process.cwd()+'/review'},write:false,bundle:true,format:'iife',minify:true});
const original=read('RuLive.html','utf8').replace(/const MODEL_DATA="[^"]+"/,()=> 'const MODEL_DATA="'+read((before?'../master-round-2/':'')+'assets/RuLive-Master.glb').toString('base64')+'"');
const marker=original.indexOf('";\n',original.indexOf('const MODEL_DATA="'))+3;
if(marker<4)throw new Error('bundle layout');
write('build/audit.html',original.slice(0,marker)+compiled.outputFiles[0].text.replaceAll('</script','<\\/script')+'</script></body></html>');
const browser=await chromium.launch({executablePath:process.env.CHROMIUM,channel:process.env.CHROMIUM?undefined:'chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1120,height:700},offline:true,reducedMotion:'reduce'});
 const errors=[], results={};
 const originalShots=before?{}:JSON.parse(read('audit/baseline.json','utf8')).results;
 page.on('pageerror',e=>{console.log(e);errors.push(e.message)});
 page.on('console',m=>{if(m.type()==='error'){console.log(m.text().slice(0,200));errors.push(m.text().slice(0,200))}});
 await page.goto(pathToFileURL('build/audit.html').href);
 await page.waitForSelector('canvas[data-camera="Campus"]',{timeout:60000});
 await page.addStyleTag({content:'main > :not(canvas){display:none!important}'});
 for(const [name,shot] of Object.entries(cameras)){
   
   results[name]=await page.evaluate(args=>window.probe(args),[name,shot]);
   await page.screenshot({path:'audit/'+dest+'/'+name+'.png'});
   const before=originalShots[name]||results[name], now=results[name];
   const delta=Math.max(...[...before.eye,...before.target,before.fov].map((v,i)=>Math.abs(v-[...now.eye,...now.target,now.fov][i])));
   if(delta>1e-6) errors.push(name+' differs by '+delta);
   console.log(name,results[name].mainPassCalls,delta);
 }
 write('audit/'+dest+'.json',JSON.stringify({errors,results},null,2)+'\n');
}finally{await browser.close()}
