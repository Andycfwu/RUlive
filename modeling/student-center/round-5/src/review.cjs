const {chromium}=require('../../../../master-round-4-lsc/node_modules/playwright-core')
const fs=require('fs'),assert=require('node:assert/strict'),{pathToFileURL}=require('url')
const ids=Object.keys(JSON.parse(fs.readFileSync('cameras.json')))
const packet='../../round-5/4160/baseline/'
for(const id of Object.keys(JSON.parse(fs.readFileSync(packet+'cameras.json')))){
 assert(fs.readFileSync('previews/before-'+id+'.png').equals(fs.readFileSync(packet+id+'.png')))
 console.log(id,'matches baseline bytes')
}
for(const mode of ['before','after','study']){
 const rows=fs.readFileSync('.work/'+mode+'.log','utf8').trim().split('\n').map(x=>x.split(' '))
 assert.deepEqual(rows.map(r=>r[0]),ids)
 console.log(mode,ids.length,'views, max camera error',Math.max(...rows.map(r=>+r[1])))
}
;(async()=>{
 const b=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'})
 try{
 for(const width of [1280,390]){
  const page=await b.newPage({viewport:{width,height:860},offline:true})
  const errs=[];page.on('pageerror',e=>errs.push(String(e)))
  await page.goto(pathToFileURL('previews/index.html').href+'#patio-right/study')
  assert.equal(await page.inputValue('#view'),'patio-right')
  for(const mode of ['base','trial']){
   await page.click('#'+mode)
   for(const id of ids){
    await page.selectOption('#view',id)
    const paths=await page.evaluate(async()=>{
     const imgs=Array.from(document.images)
     await Promise.all(imgs.map(im=>im.decode()))
     if(document.documentElement.scrollWidth>innerWidth||imgs.some(im=>im.naturalWidth!==960||im.naturalHeight!==600))throw Error('invalid frame')
     return imgs.map(im=>im.getAttribute('src'))
    })
    assert.deepEqual(paths,['before-'+id+'.png',(mode==='trial'?'study-':'')+id+'.png'])
   }
   for(const [id,v] of [['old','100'],['half','50'],['new','0']]){
    await page.click('#'+id);assert.equal(await page.inputValue('#slide'),v)
   }
   await page.click('#next');assert.equal(await page.inputValue('#view'),ids[0])
   await page.click('#prev');assert.equal(await page.inputValue('#view'),ids.at(-1))
  }
  assert.deepEqual(errs,[])
  console.log('offline',width,'px',ids.length*2,'comparison pairs decoded, controls and width passed')
  await page.close()
 }
 }finally{await b.close()}
})()
