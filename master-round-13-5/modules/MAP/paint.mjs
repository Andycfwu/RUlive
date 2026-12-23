import {visible} from './data.mjs'
const colors={unknown:'#e3e9de',lawn:'#dcebd7',meadow:'#d4e7cc',farm:'#d4e3bd',field:'#c8e3bd',wood:'#b8d8b5',bed:'#bedcb7',court:'#cee0db',parking:'#d6dcdd',drive:'#cfd6da',road:'#c8d0d5',curb:'#e7ebea',plaza:'#eee6d7',brick:'#efdfcf',hardscape:'#f4f1e9',walk:'#fafaf4',crossing:'#f6f6f0',mark:'#fdfdf9',inlet:'#a9b4b6'}
export function layout(w,h,card,chips){
 const small=w<=800
 const top=small?Math.max(121,chips+5):108
 const end=small?(card>top?Math.min(h-top-96,h-card+21):Math.min(385,h*.46)):42
 const left=small?16:Math.min(402,w*.32)
 const right=small?15:86
 return {small,left,right,top,end,x:(left+w-right)/2,y:Math.max(top+46,(top+h-end)/2+22)}
}
export function background(canvas,map,selection,view,pad,dpr){
 const {w,h,z,e,n}=view,ww=w+2*pad,hh=h+2*pad
 const width=Math.round(ww*dpr),height=Math.round(hh*dpr)
 if(canvas.width!==width||canvas.height!==height){canvas.width=width;canvas.height=height}
 const c=canvas.getContext('2d',{alpha:false})
 const box=[e-(ww/2+10)/z,n-(hh/2+10)/z,e+(ww/2+10)/z,n+(hh/2+10)/z]
 const rows=visible(map,box)
 c.resetTransform();c.fillStyle='#dcebd7';c.fillRect(0,0,width,height)
 c.setTransform(z*dpr,0,0,z*dpr,(ww*.5-e*z)*dpr,(hh*.5+n*z)*dpr)
 c.lineJoin='round'
 c.lineWidth=.64/z
 for(const cell of rows.cells){
  for(const [material,p] of cell.paths()){
   c.fillStyle=c.strokeStyle=colors[material]||colors.walk
   c.fill(p,'evenodd');c.stroke(p)
  }
 }
 const blocks=rows.buildings.sort((a,b)=>b.area-a.area)
 const depth=Math.min(5.4,z*2.6)
 c.save();c.translate(0,depth/z);c.fillStyle='#abb8b3'
 for(const b of blocks)if(b.name)c.fill(b.path,'evenodd')
 c.restore()
 function draw(b,selected){
  c.fillStyle=selected?'#f7b2ac':b.name?'#fffcf6':'#ecefe9'
  c.strokeStyle=selected?'#c81035':b.name?'#abb6b2':'#cbd2cb'
  c.lineWidth=(selected?1.85:1.1)/z
  c.fill(b.path,'evenodd');c.stroke(b.path)
 }
 for(const b of blocks)if(b!==selection)draw(b,false)
 if(selection)draw(selection,true)
 return rows
}
