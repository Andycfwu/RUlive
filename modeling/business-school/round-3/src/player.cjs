const {chromium}=require('../../../apartments-b/.work/node_modules/playwright-core')
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHROME,args:['--mute-audio','--autoplay-policy=no-user-gesture-required']})
 const p=await b.newPage({viewport:{width:854,height:600},deviceScaleFactor:.34})
 p.setDefaultTimeout(6000)
 try{
 for(const [id,cues] of Object.entries(JSON.parse(process.argv[2]))){
 try{
 await p.goto('https://www.youtube.com/watch?v='+id+'&t='+cues[0]+'s',{waitUntil:'domcontentloaded',timeout:30000})
 await p.waitForTimeout(6500)
 console.log(await p.title())
 for(const cue of cues){
 if(await p.locator('.ad-showing').count())await p.locator('.ytp-ad-skip-button-modern,.ytp-skip-ad-button').first().click({timeout:10000})
 if(await p.locator('.ad-showing').count())break
 await p.evaluate(()=>{document.querySelector('video').muted=true;document.querySelector('video').play()});await p.waitForTimeout(500);await p.evaluate(n=>{const v=document.querySelector('video');v.pause();v.currentTime=n+.08},cue)
 await p.waitForTimeout(2300)
 console.log(id,cue,await p.locator('.ytp-time-current').allTextContents(),'PNG'+(await p.locator('#movie_player').first().screenshot({type:'jpeg',quality:79})).toString('base64')+'END')
 }
 }catch(e){console.log(e.message.slice(0,200))}
 }
 }finally{await b.close()}
})()
