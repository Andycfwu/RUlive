const fs=require('node:fs'), path=require('node:path')
const dep=path.resolve('../../apartments-b/.work/node_modules/')
const {chromium}=require(dep+'/playwright-core'),esbuild=require(dep+'/esbuild')
const block=process.argv.includes('--before')
const shots={
 BeckDetail:[[93,2.8,37.64],[80,4,40],47],
 Feet:[[48.7,-6.6,37.51],[52.3,17.9,45.27],62],
 Soffit:[[64,25,37.9],[40,12,46.9],62],
 ParkingScreen:[[-30,64.5,38.25],[0,69.5,48.2],52],

  Street:[[34,-73,37.7],[41,12,48],42],
  Approach:[[-39,-64,40],[40,21,48.7],37],
  Reverse:[[68,76,39],[40,11,50],49],
  RoadNE:[[46.25,-22,37.1],[46.25,9,45],57],
  RoadSW:[[46.25,45,38.05],[46.25,11,44],57],
  Entry:[[20,28,38.46],[20,45,40.3],36],
  Lobby:[[13,15,38.1],[16,45,45.5],43],
  Beck:[[125,7,37.9],[81,10,48],45],
  Parking:[[-90,46,38.3],[1,47,49.4],44],
  End:[[25,153,38.5],[14,100,49],40],
  Court:[[99,75,38.2],[32,67,48.9],48],
  Aerial:[[128,-83,145],[33,43,48],39],
  Passage:[[34,28,38],[47,3,45],62],
  Threshold:[[24,38,38.48],[20.6,45,38.8],44],
  Notch:[[92,23,37.9],[79.35,14,38.5],42],
  JambShift:[[24.14,38.1,38.48],[20.6,45,38.8],44],
  Slot:[[15,-7,38.5],[63,0,47],34],
  SlotShift:[[15.18,-6.92,38.5],[63,0,47],34],
  Oblique:[[4,39,38.45],[20.3,45,40.6],45],
}
const script=esbuild.buildSync({entryPoints:['src/view.js'],nodePaths:[dep],bundle:true,write:false,format:'iife'}).outputFiles[0].text
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME,args:['--enable-unsafe-swiftshader','--use-angle=swiftshader','--no-sandbox']})
 try {
 const page=await browser.newPage({viewport:{width:1600,height:960}})
 page.on('pageerror',console.error);page.on('console',m=>{if(m.type()==='error')throw Error(m.text())})
 await page.goto('about:blank')
 await page.addScriptTag({content:script})
 await page.evaluate(async ([model,ctx])=>window.prepare(model,ctx),[fs.readFileSync(block?'../round-2/model.glb':'model.glb').toString('base64'),JSON.parse(fs.readFileSync('.work/context.json'))])
 for(const [key,pose] of Object.entries(shots)){
  if(!['Beck','BeckDetail','Street','RoadNE','RoadSW','Feet','Soffit','ParkingScreen','Court','Entry','Notch','Aerial','Slot','SlotShift'].includes(key))continue
  const uri=await page.evaluate(pair=>window.snap(pair),pose)
  fs.writeFileSync('previews/'+(block?'Before-':'')+key+'.png',Buffer.from(uri.split(',')[1],'base64'))
  console.log(key)
 }
 }finally{await browser.close()}
})()
