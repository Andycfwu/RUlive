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
 'A-Shops':[[-102,-38,36.62],[-114,-23,38.7],25],
 'A-Tower':'Tower','C-Street':'FrontC',
 'C-Door':[[81.6,39.8,38.1],[86.2,41.7,38.25],23],
 'C-Access':[[159,17,38.9],[165,10,39],29],
 'B-OuterLead':[[-18.84,64.8,37.35],[-18.84,54.65,38.05],24],
 'B-InnerLead':[[-19.33,27.7,36.85],[-19.33,39.21,38],24],
 'B-RearWest':[[-34,72,38],[-34,54.65,39.4],23],
 'B-RearMiddle':[[-10,72,38],[-10,54.65,39.4],23],
 'B-RearEast':[[14,72,38],[14,54.65,39.4],23],
 'B-Return':[[32,71,38],[42,53.9,39.4],23],
 'B-Context':[[-6,121,54],[1,51,42],22]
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
   for(const on of key.startsWith('B-')?[true]:[true,false]){
     const name=key+(on?'':'-off');
     results[name]=await page.evaluate(args=>window.shot(args),[pose,on]);
     await page.screenshot({path:dest+'/'+name+'.png'});
     console.log(name);
   }
 }
 assert.deepEqual(errors,[]);
 write(dest+'/cameras.json',JSON.stringify({model:JSON.parse(read('assets/export.json')).Master.sha256,errors,results},null,2)+'\n');
}finally{await browser.close()}
