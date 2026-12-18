// Supplemental checks with the same cameras, GLB, shaders and lights as the master.
import {chromium} from 'playwright-core';
import {readFileSync as read,writeFileSync as write,mkdirSync} from 'node:fs';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {build} from 'esbuild';
import assert from 'node:assert/strict';
process.chdir(fileURLToPath(new URL('..',import.meta.url)));
const dest='audit/handoff';
mkdirSync(dest,{recursive:true});
const original=read('RuLive.html','utf8');
const diagnostic=`
window.shot=async ([pose,glass])=>{
 let p=Array.isArray(pose)?{eye:streetPoint(...pose[0]).toArray(),target:streetPoint(...pose[1]).toArray(),lens:pose[2]}:views.shots[pose];
 camera.position.copy(vec(p.eye));controls.target.copy(vec(p.target));
 camera.fov=THREE.MathUtils.radToDeg(2*Math.atan(18/(p.lens*camera.aspect)));
 camera.updateProjectionMatrix();controls.maxPolarAngle=Math.PI;
 controls.update();setGlass(glass);schedule();
 await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
 return {eye:camera.position.toArray(),target:controls.target.toArray(),fov:camera.fov,glass};
};`;
const poses={
 'A-Market':'Market','A-Tower':'Tower','C-Garden':'GardenC',
 'C-Door':[[81.6,39.8,38.1],[86.2,41.7,38.25],23],
 'LSC-Canopy':'Entrance','LSC-Court':'Forecourt'
};
const compiled=await build({stdin:{contents:read('review/main.js','utf8')+diagnostic,resolveDir:process.cwd()+'/review'},write:false,bundle:true,format:'iife',minify:true});
const marker=original.indexOf('";\n',original.indexOf('const MODEL_DATA="'))+3;
assert(marker>3);
write('build/handoff.html',original.slice(0,marker)+compiled.outputFiles[0].text.replaceAll('</script','<\\/script')+'</script></body></html>');
const browser=await chromium.launch({executablePath:process.env.CHROMIUM,channel:process.env.CHROMIUM?undefined:'chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1120,height:700},offline:true,reducedMotion:'reduce'});
 const errors=[],results={};
 page.on('pageerror',e=>errors.push(e.message));
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,200))});
 await page.goto(pathToFileURL('build/handoff.html').href);
 await page.waitForSelector('canvas[data-camera="Campus"]',{timeout:60000});
 await page.addStyleTag({content:'main > :not(canvas){display:none!important}'});
 for(const [key,pose] of Object.entries(poses)){
   for(const on of [true,false]){
     const name=key+(on?'':'-off');
     results[name]=await page.evaluate(args=>window.shot(args),[pose,on]);
     await page.screenshot({path:dest+'/'+name+'.png'});
     console.log(name);
   }
 }
 for(const key of Object.keys(poses))
   assert(!read(dest+'/'+key+'.png').equals(read(dest+'/'+key+'-off.png')),key+' glass was unchanged');
 assert.deepEqual(errors,[]);
 write(dest+'/cameras.json',JSON.stringify({model:JSON.parse(read('assets/export.json')).Master.sha256,errors,results},null,2)+'\n');
}finally{await browser.close()}
