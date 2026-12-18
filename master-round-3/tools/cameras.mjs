// Render supplemental cameras with the existing master viewer, without touching the bundle.
import {chromium} from 'playwright-core';
import {build} from 'esbuild';
import {readFileSync as read,writeFileSync as write,mkdirSync} from 'node:fs';
import {pathToFileURL} from 'node:url';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('..',import.meta.url)));
mkdirSync('audit/views',{recursive:true});
mkdirSync('build',{recursive:true});
const cameras={
  'A-Apron':[[-101,-82,37],[-111,-82,36.1],26],
  'A-Treads':[[-117,-93.3,36.4],[-122,-90.4,35.47],22],
  'A-Tower':'Tower','A-Entry':[[-99,-88,37.4],[-113,-80,39],29],
  'A-Passage':[[-109,-92,36.9],[-128,-92,37.6],22],
  'A-NorthPassage':[[-109,-72.95,36.9],[-128,-72.95,37.5],23],
  'A-Shops':[[-102,-38,36.62],[-114,-23,38.7],25],
  'A-Reverse':[[-223,-64,55],[-126,-66,46],19],
  'B-Threshold':[[-8.65,-7.1,36.15],[-8.65,-4.7,35.56],25],
  'B-Door':[[-15.1,-12.2,36.78],[-8.49,-4.65,37.49],33],
  'B-Shops':[[-18.2,-15.9,36.69],[-34.2,-4.62,37.5],28],
  'B-Passage':[[75,31,38.28],[50,31,41.8],29],
  'B-Reverse':[[78,139,69],[1,38,46],29],
  'B-Corner':'Corner','B-Street':'Street','B-CourtWall':'CourtWall',
  'C-Street':[[67,-29,39.3],[111,-5,45.4],31],
  'C-Door':[[81.6,39.8,38.1],[86.2,41.7,38.25],23],
  'C-Access':[[159,17,38.9],[165,10,39],29],
  'C-Inside':[[88,33.6,38.2],[99,32,38.7],22],
  'C-Portal':[[146,-19,39.1],[155,-3,42],25],
  'C-CourtWest':[[134,32,39],[98,26,42],34],
  'C-Detail':[[133,-12,48],[129,-5,47],32],
  'C-Reverse':[[202,92,72],[138,28,49],29],
  'LSC-Sill':[[38.6,104,37.65],[38.6,98.65,37.18],46],
  'LSC-PlazaDoor':[[60.7,19.5,36.7],[60.7,25.75,36.9],56],
  'LSC-street':[[50,129,38.3],[50,98,40.1],45],
  'LSC-entrance':[[40.5,115,38.3],[41.3,99,40.1],42],
  'LSC-court':[[72,11,36.86],[57,21,39.7],62],
  'LSC-reverse':[[107,-30,51],[35,39,39],50],
  'LSC-roof':[[-32,103,132],[38,50,40],58]
};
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
const original=read('RuLive.html','utf8');
const marker=original.indexOf('";\n',original.indexOf('const MODEL_DATA="'))+3;
if(marker<4)throw new Error('bundle layout');
write('build/audit.html',original.slice(0,marker)+compiled.outputFiles[0].text.replaceAll('</script','<\\/script')+'</script></body></html>');
const browser=await chromium.launch({executablePath:process.env.CHROMIUM,channel:process.env.CHROMIUM?undefined:'chrome',args:['--enable-unsafe-swiftshader','--use-angle=swiftshader']});
try{
 const page=await browser.newPage({viewport:{width:1120,height:700},offline:true,reducedMotion:'reduce'});
 const errors=[], results={};
 const originalShots=JSON.parse(read('../master-round-2/audit/cameras.json','utf8')).results;
 page.on('pageerror',e=>{console.log(e);errors.push(e.message)});
 page.on('console',m=>{if(m.type()==='error'){console.log(m.text().slice(0,200));errors.push(m.text().slice(0,200))}});
 await page.goto(pathToFileURL('build/audit.html').href);
 await page.waitForSelector('canvas[data-camera="Campus"]',{timeout:60000});
 await page.addStyleTag({content:'main > :not(canvas){display:none!important}'});
 for(const [name,shot] of Object.entries(cameras)){
   if(process.argv[2]&&!name.startsWith(process.argv[2]))continue;
   results[name]=await page.evaluate(args=>window.probe(args),[name,shot]);
   await page.screenshot({path:'audit/views/'+name+'.png'});
   const before=originalShots[name], now=results[name];
   const delta=Math.max(...[...before.eye,...before.target,before.fov].map((v,i)=>Math.abs(v-[...now.eye,...now.target,now.fov][i])));
   if(delta>1e-6) errors.push(name+' differs by '+delta);
   console.log(name,results[name].mainPassCalls,delta);
 }
 write('audit/cameras'+(process.argv[2]||'')+'.json',JSON.stringify({errors,results},null,2)+'\n');
}finally{await browser.close()}
