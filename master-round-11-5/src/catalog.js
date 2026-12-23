import {createSearch} from '../../master-round-10-5/REG/out/search.mjs'
const $=k=>document.getElementById(k),q=new URLSearchParams(location.search)
async function start(){
 const res=await fetch('/search.json'),catalog=await res.json(),search=createSearch(catalog)
 window.RUL={catalog,search,hash:res.headers.get('X-RuLive-Manifest')}
 const only=q.has('search')||q.has('q')||q.get('view')==='search'
 $('lookup').placeholder='Search '+catalog.length+' places'
 function go(a){
  const key=a.campus||(a.district==='CD'&&['cook','douglass'].includes($('campus').value)?$('campus').value:null)
  if(!key){$('note').textContent='Campus unresolved. Choose Cook or Douglass first.';return}
  if(window.RUN){$('lookup').value='';RUN.load(key,a.id);return}
  location.href='/?campus='+key+'&building='+encodeURIComponent(a.id)
 }
 function update(){
  const value=$('lookup').value,rows=value?search(value):catalog.filter(a=>a.campus===$('campus').value)
  $('results').replaceChildren(...rows.slice(0,12).map(a=>new Option(a.name,a.id)))
  if(!only)return
  $('summary').textContent=rows.length+' results · '+catalog.length+' places in the catalog'
  $('matches').replaceChildren(...rows.slice(0,80).map(a=>{
   const b=document.createElement('button'),t=document.createElement('strong'),line=document.createElement('span')
   t.textContent=a.name;line.textContent=[a.id,a.address,a.campus||'Campus unresolved',a.available?'View in 3D':'Catalog only'].filter(Boolean).join('  ·  ')
   b.append(t,line);b.onclick=()=>go(a);return b
  }))
 }
 $('lookup').oninput=update
 $('lookup').onchange=()=>{const a=search($('lookup').value)[0];if(!only&&a&&a.id===$('lookup').value)go(a)}
 $('lookup').onkeydown=e=>{if(e.key==='Enter'&&!only){const a=search(e.target.value)[0];if(a)go(a);else $('note').textContent='No catalog match'}}
 if(only){
  document.body.classList.add('catalog')
  $('campus').value=q.get('campus')||'livingston'
  $('lookup').value=q.get('q')||q.get('search')?.replace(/^1$/,'')||''
  $('campus').onchange=()=>{$('lookup').value='';update()}
  $('release').textContent='Open 3D';$('release').onclick=()=>location.href='/?campus='+$('campus').value
  update();return
 }
 const script=document.createElement('script');script.src='/view.js';document.head.append(script)
}
start().catch(e=>{$('note').textContent=e.message})
