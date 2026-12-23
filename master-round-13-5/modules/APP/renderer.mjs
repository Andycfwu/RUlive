export function scene(host,notice,review){
 let forceCamera=false,frame,timer,next,key,loaded,started,focusDefault=false
 const win=()=>frame?.contentWindow
 function drop(){
  clearInterval(timer);timer=null
  try{win()?.shutdown?.()}catch{}
  window.removeEventListener('message',onFailure)
  frame?.remove();frame=null;loaded=null;key=null
 }
 function onFailure(e){
  if(frame&&e.source===win()&&e.origin===location.origin&&e.data==='rul-scene-error')fail('3D unavailable on this browser. Search and Map still work.')
 }
 function fail(message){
  const prev=key;drop();key=prev;notice(message,true)
 }
 function tick(){
  try{
   const w=win(),run=w?.RUN
   if(w?.sceneError||w?.document.getElementById('state')?.textContent.startsWith('Preview unavailable'))return fail('3D unavailable on this browser. Search and Map still work.')
   if(!run){if(performance.now()-started>20000)fail('Scene timed out. Try Map or reload.');return}
   if(key!==loaded){
    const a=run.snapshot()
    if(forceCamera||loaded||a.selected!==next[1]||a.mode!==next[3]||a.shot!==next[4])run.load(...next)
    if(focusDefault){
      // Pull the inherited wide overview within the selected model's detail radius.
      const narrow=host.clientWidth<760
      run.camera(narrow?[153,26,128]:[8,47,251],narrow?[114,-9,170]:[86,0,207])
    }
    forceCamera=false;loaded=key
   }
   const snap=run.snapshot()
   if(snap.busy){if(next[3]==='orbit'&&snap.drawn.some(([id])=>id==='building:'+next[1]))notice('');return}
   if(snap.errors.length)return fail('Part of the scene could not load.')
   if(snap.unloaded||snap.mode!==next[3])return fail('This exterior view is unavailable.')
   notice('');clearInterval(timer);timer=null
  }catch{fail('Scene unavailable. Search and Map still work.')}
 }
 function update(state,force=false){
  if(state.mode==='map'){drop();notice('');return}
  const id=state.buildingId,eye=state.mode==='walk'
  const shot=eye?(state.shot??(id==='3834'?17:['3133','4160','6290','8320','4177'].includes(id)?2:id==='4147'?4:id==='4153'?7:1)):([0,({3834:5,3133:9,6290:9,4160:26})[id]].includes(state.shot)?state.shot:0)
  focusDefault=id==='4160'&&!eye&&![0,26].includes(state.shot)
  next=[state.campus,id,undefined,eye?'eye':'orbit',shot]
  if(!force&&JSON.stringify([next,focusDefault])===key)return
  forceCamera=force;key=JSON.stringify([next,focusDefault]);started=performance.now();notice('Loading campus…')
  if(!frame){
   const url=new URL('./viewer.html',import.meta.url)
   url.search=new URLSearchParams({campus:next[0],building:id,view:next[3],shot})
   const q=new URLSearchParams(location.search)
   if(review)url.searchParams.set('review','1')
   if(focusDefault)url.searchParams.set('arrival','1')
   for(const name of ['bridge',...(review?['study','baseline']:[])])if(q.has(name))url.searchParams.set(name,q.get(name))
   window.addEventListener('message',onFailure)
   frame=document.createElement('iframe');frame.title='RuLive campus scene';frame.src=url;host.append(frame)
  }
  if(!timer)timer=setInterval(tick,90)
  tick()
 }
 return {update,destroy:drop,reset:s=>update(s,true),retry(s){drop();update(s)},click(id){win()?.document.getElementById(id)?.click()},
 key(type,code){const w=win();if(w?.RUN)w.dispatchEvent(new w.KeyboardEvent(type,{code}))}}
}
