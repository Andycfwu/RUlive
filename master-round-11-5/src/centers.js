export const presets={
 '3834':[2,17,19,15],
 '3133':[1,2,12,5],
 '6290':[1,2,10,4],
 '8320':[1,2,13,15],
 '4160':[7,2,13,9]
}
export function isHigh(id,i){
 return i===0||({3834:5,3133:9,6290:9,4160:26})[id]===i
}
export function centerUI(go,pose){
 const buttons=document.querySelectorAll('[data-center]')
 for(const el of buttons)el.onclick=()=>go(el.dataset.center)
 for(const el of document.querySelectorAll('[data-shot]'))el.onclick=()=>pose(+el.dataset.shot)
}
