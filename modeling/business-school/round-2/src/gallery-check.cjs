const {chromium}=require('../../../apartments-b/.work/node_modules/playwright-core')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs'),assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME})
 try{
 const p=await b.newPage()
 const report={widths:[1320,390],referenceIdentical:[],cameraErrorMax:0,framePairs:0,errors:[]}
 const pre=JSON.parse(fs.readFileSync('previews/before/cameras.json'))
 const post=JSON.parse(fs.readFileSync('previews/after/cameras.json'))
 for(const id in pre){
   const name=id.slice(5)+'.jpg',file='previews/before/'+name
   const master='../../round-6/follow-up/views/'+id+'.jpg'
   if(fs.existsSync(master)){
    assert(fs.readFileSync(master).equals(fs.readFileSync(file)))
    report.referenceIdentical.push(id)
   }
   for(const key of ['eye','target','fov']){
    const diffs=[].concat(pre[id][key]).map((a,i)=>Math.abs(a-[].concat(post[id][key])[i]))
    report.cameraErrorMax=Math.max(report.cameraErrorMax,...diffs)
   }
   report.framePairs++
 }
 assert.equal(report.referenceIdentical.length,6);assert(report.cameraErrorMax<1e-5)
 p.on('pageerror',e=>report.errors.push(e.message))
 await p.goto(pathToFileURL('previews/index.html').href)
 for(const width of report.widths){
  await p.setViewportSize({width,height:845})
  const scan=async()=>await p.evaluate(async()=>{
   for(const im of document.images)if(!im.hidden){await im.decode().catch(e=>{throw Error(im.src+String(e))});if(im.src.endsWith('jpg')&&(im.naturalWidth!==1024||im.naturalHeight!==640))throw Error('size')}
   if(document.documentElement.scrollWidth>innerWidth+1)throw Error('overflow '+innerWidth)
  })
  const n=await p.locator('option').count()
  for(let i=0;i<n;i++){
   await p.selectOption('select',{index:i})
   await scan()
   if(await p.isVisible('#split')){
    for(const id of ['#prior','#split','#current']){
      await p.click(id)
      assert.equal(await p.getAttribute(id,'aria-pressed'),'true')
    }
   }
  }
  await p.selectOption('select',{index:0});await p.click('#play');await p.waitForFunction(()=>+document.querySelector('#step').value>0)
  await p.click('#play')
  for(let i=0;i<13;i++){
   await p.evaluate(i=>{const t=document.querySelector('#step');t.value=i;t.dispatchEvent(new Event('input'))},i)
   await scan()
  }
  await p.click('#next');await p.click('#prev')
 }
 assert.deepEqual(report.errors,[])
 fs.writeFileSync('gallery.json',JSON.stringify(report,null,2)+'\n');console.log(report)
 }finally{await b.close()}
})()
