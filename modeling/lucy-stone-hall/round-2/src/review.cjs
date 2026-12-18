const fs=require('node:fs'), path=require('node:path')
const dep=path.resolve('../../apartments-b/.work/node_modules/')
const {chromium}=require(dep+'/playwright-core'),esbuild=require(dep+'/esbuild')
const block=process.argv.includes('--block')
const shots={
 Pass:[[510.0,471.3,38.4],[523.3,463.4,38.55],62],
 PassBack:[[527,462,38.45],[508,473,38.7],57],
 Classroom:[[515.5,482.2,38.39],[518.05,485.9,38.58],57],
 Canopy:[[466.5,498,38.33],[460.8,508.8,39.35],38],
 Bearing:[[508,382,38.35],[516.4,375.1,40.3],57],
 Glass:[[522.5,367.5,38.4],[515.6,373.8,41.39],68],

 Brick:[[478.8,476.6,38.36],[515.3,481.8,41.7],37],
 Light:[[478.8,476.6,38.36],[502,456.8,40.1],37],
 Fork:[[473.9,475.3,38.48],[505,470.8,41.2],45],
 BrickBack:[[517.2,484.9,38.38],[488,477.5,38],67],
 LightBack:[[503.719,459.588,38.35],[491,467.5,38.32],71],
 Loop:[[505,541.7,38.3],[490,522.5,41.65],40],
 Court:[[471.1,491,38.39],[478.6,508.1,41.65],46],
 Reverse:[[485.3,516,38.38],[475,502,38.65],65],
 Behind:[[482.7,512.6,38.33],[492,526.2,38.6],60],
 Towers:[[415,566,37.92],[450,539,40.55],32],
 Quads:[[482,317,38.25],[506,363,42.7],29],
 Link:[[496,391,38.42],[515,374,41.9],48],
 LinkEast:[[535,354,38.4],[515,372,42.7],39],
 East:[[582,494,38.46],[545,468,41.1],33],
 Elbow:[[550,440,38.4],[521,466,42.4],39],
 West:[[475,409,38.58],[512,422,40],39],
 Bside:[[567,397,38.48],[525,418,40.6],33],
 Aerial:[[342,370,187],[499,454,41],44],
 Entry:[[492.7,461.5,38.43],[504.5,457.4,39.3],41],
 Frame:[[500,450,38.4],[522,469,39.55],49],
 Sign:[[471,501.7,38.4],[480,508,42.65],53],
 Detail:[[500,484,39.2],[509,488,43],46],
}
for(let i=-3;i<=3;i++) shots['Move'+(i+3)]=[[506.8+i*.09,467.5,38.37],[522,469,39.55],49]
const script=esbuild.buildSync({entryPoints:['src/view.js'],nodePaths:[dep],bundle:true,write:false,format:'iife'}).outputFiles[0].text
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--no-sandbox']})
 try {
 const page=await browser.newPage({viewport:{width:1600,height:960}})
 page.on('pageerror',console.error);page.on('console',m=>{if(m.type()==='error')throw Error(m.text())})
 await page.goto('about:blank')
 await page.addScriptTag({content:script})
 await page.evaluate(async ([model,ctx])=>window.prepare(model,ctx),[fs.readFileSync(block?'../round-1/model.glb':'model.glb').toString('base64'),JSON.parse(fs.readFileSync('.work/context.json'))])
 for(const [key,pose] of Object.entries(shots)){
  if(!['Pass','PassBack','Classroom','Canopy','Bearing','Glass','Brick','Light','Aerial','Court','Quads','Towers','Loop','Link','LinkEast','Fork'].includes(key) && (block || !key.startsWith('Move')))continue
  const uri=await page.evaluate(pair=>window.snap(pair),pose)
  fs.writeFileSync('previews/'+(block?'Before-':'')+key+'.png',Buffer.from(uri.split(',')[1],'base64'))
  console.log(key)
 }
 }finally{await browser.close()}
})()
