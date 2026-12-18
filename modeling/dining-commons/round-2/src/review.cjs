const fs=require('fs'),assert=require('node:assert/strict')
const {chromium}=require('../../../../master-round-5/node_modules/playwright-core')
const keys=Object.keys(require('../cameras.json'))
for(const k of ['before','hall','after','study','motion']){
 const rows=fs.readFileSync('.work/'+k+'.log','utf8').trim().split('\n').map(line=>line.split(' '))
 assert.deepEqual(rows.map(r=>r[0]),k==='motion'?Object.keys(require('../motion.json')):k==='study'?keys.filter(q=>['carr','stair','south','service'].includes(q)):k==='hall'?keys.filter(q=>['roof','bridge-se','bridge-nw','stair','joint-din','court','roof-high'].includes(q)):keys)
 const max=Math.max(...rows.map(r=>+r[1]));assert(max<1e-5)
 console.log(k,rows.length,'max camera error',max)
}
;(async()=>{
 const browser=await chromium.launch(process.env.CHROME?{executablePath:process.env.CHROME}:{channel:'chrome'})
 try{
 for(const width of [1280,390]){
 const p=await browser.newPage({viewport:{width,height:860},offline:true})
 const errors=[];p.on('pageerror',e=>errors.push(e.message))
 await p.goto(require('url').pathToFileURL('previews/index.html').href)
 const result=await p.evaluate(async()=>{
  let count=0,max=0
  const seen=[]
  for(let i=0;i<28;i++){
   seen.push(cam.value)
   for(const b of buttons.filter(q=>!q.hidden)){
    b.click()
    await Promise.all([...document.images].map(img=>img.decode()))
    if($('proposal').naturalWidth!==1024||$('proposal').naturalHeight!==640||!$('proposal').src.endsWith(b.dataset.layer+'-'+cam.value+'.png'))throw Error('Wrong image')
    max=Math.max(max,document.documentElement.scrollWidth-innerWidth)
    count++
   }
   if(!$('pan').hidden){
    for(let j=0;j<9;j++){
     $('slide').value=j;$('slide').oninput();await $('proposal').decode()
    }
   }
   $('next').click()
  }
  return {count,seen,max}
 })
 assert.deepEqual(result.seen.sort(),keys.slice().sort());assert.equal(result.count,67);assert.equal(result.max,0)
 await p.click('#prev');assert.equal(await p.inputValue('#cam'),'roof')
 await p.selectOption('#cam','dining');await p.click('[data-layer=after]')
 await p.focus('#split');await p.keyboard.press('ArrowRight');assert.equal(await p.inputValue('#split'),'1')
 assert.deepEqual(errors,[]);console.log(width,'px · 67 decoded · controls pass · no overflow or page errors')
 await p.close()
 }
 }finally{await browser.close()}
})()
