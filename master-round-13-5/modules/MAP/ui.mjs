const art={
 plus:'M5 12h14M12 5v14',minus:'M5 12h14',fit:'M3 9V4h5m8 0h5v5M3 15v5h5m8 0h5v-5M9 9h6v6H9z',
 north:'M12 2l8 20-8-4-8 4z',
 building:'M6 21V4q0-2 2-2h8q2 0 2 2v17M6 9H3a1 1 0 0 0-1 1v11h20V10a1 1 0 0 0-1-1h-3M10 6h4m-4 4h4m-4 4h4m-4 7v-3h4v3',
 hall:'M2 9l10-5 10 5-10 5zM6 11v5q6 5 12 0v-5m3-1v7',
 book:'M2 4q4-2 10 1 6-3 10-1v15q-5-2-10 1-5-3-10-1zM12 5v15',
 food:'M4 2v6q0 3 3 3t3-3V2M7 2v20M19 22V2q-5 3-5 11h5',
 bus:'M4 17h16V6q0-3-8-3T4 6zM4 11h16M7 14h1m8 0h1M6 17v3m12-3v3M12 4v7'
}
export function icon(kind,size=21){
 const ns='http://www.w3.org/2000/svg',s=document.createElementNS(ns,'svg'),p=document.createElementNS(ns,'path')
 for(const [k,v] of Object.entries({viewBox:'0 0 24 24',width:size,height:size,'aria-hidden':'true',fill:kind==='north'?'currentColor':'none',stroke:'currentColor','stroke-width':1.7,'stroke-linecap':'round','stroke-linejoin':'round'}))s.setAttribute(k,v)
 p.setAttribute('d',art[kind]);s.append(p);return s
}
export function node(parent,type,cls,text){
 const n=parent.ownerDocument.createElement(type);n.className=cls;if(text)n.textContent=text;parent.append(n);return n
}
export function button(parent,label,kind,action){
 const el=node(parent,'button',kind)
 el.type='button';el.setAttribute('aria-label',label);el.title=label;el.onclick=action
 if(art[kind]&&parent.closest(".tools"))el.append(icon(kind))
 return el
}
export const css=`
.ru-map12{position:absolute;inset:0;overflow:hidden;isolation:isolate;background:#dcebd7;color:var(--ru-ink,#1a202a);font:inherit;--map-red:var(--ru-accent,#c81035);--panel:var(--ru-panel,#fff);--shadow:0 6px 23px #172a3d20,0 1px 5px #10212d1c;user-select:none;-webkit-user-select:none}
.ru-map12 [hidden]{display:none!important}
.ru-map12 *{box-sizing:border-box}
.ru-map12 canvas{position:absolute;inset:0;width:100%;height:100%;cursor:grab;touch-action:none;outline-offset:-5px}
.ru-map12 canvas:active{cursor:grabbing}
.ru-map12 button{appearance:none;position:relative;display:flex;align-items:center;justify-content:center;min-height:44px;min-width:44px;border:none;font:inherit;color:inherit;cursor:pointer;touch-action:manipulation;background:transparent;padding:0;-webkit-tap-highlight-color:transparent}
.ru-map12 button:hover{filter:brightness(.95)}
.ru-map12 :focus-visible{outline:3px solid #1763a7;outline-offset:2px}
.ru-map12 .tools{position:absolute;right:max(22px,env(safe-area-inset-right));top:50%;transform:translateY(-50%);display:grid;gap:11px}
.ru-map12 .tools>*,.ru-map12 .bubble,.ru-map12 .status{background:var(--panel);border-radius:16px;box-shadow:var(--shadow)}
.ru-map12 .tools button{width:48px;height:48px}
.ru-map12 .tools .north{color:var(--map-red)}
.ru-map12 .tools .minus:after{content:'';position:absolute;top:0;width:28px;border-top:1px solid #101a291c}
.ru-map12 .tools button:disabled{opacity:.45}
.ru-map12 .labels{position:absolute;inset:0;pointer-events:none}
.ru-map12 .labels button{position:absolute;top:0;left:0;pointer-events:auto;touch-action:none;font-size:14px;font-weight:650;white-space:nowrap;text-shadow:0 0 3px white,0 1px 3px white,1px 0 2px white,-1px 0 2px white;gap:7px;color:#40536b}
.ru-map12 .labels .bus{color:#246da0}
.ru-map12 .labels .food{color:#a95a22}
.ru-map12 .labels .book{color:#715299}
.ru-map12 .badge{display:grid;place-items:center;color:white;background:var(--badge);width:24px;height:24px;border-radius:50%;box-shadow:0 1px 4px #1a202a22;border:1px solid #fffc}
.ru-map12 .labels .selected{display:flex;flex-direction:column;gap:7px;align-items:center;color:var(--map-red);font-size:15px;text-shadow:none;line-height:18px;letter-spacing:-.25px}
.ru-map12 .bubble{border-radius:14px;padding:10px 15px;max-width:100%;overflow:hidden;text-overflow:ellipsis}
.ru-map12 .tear{display:grid;place-items:center;color:#fff;background:var(--map-red);width:45px;height:45px;border:2px solid white;border-radius:50% 50% 6px;box-shadow:0 3px 10px #82042040;transform:rotate(45deg)}
.ru-map12 .tear svg{transform:rotate(-45deg)}
.ru-map12 .credit{position:absolute;bottom:max(6px,env(safe-area-inset-bottom));right:10px;background:#ffffffd9;border-radius:6px;padding:3px 7px;font-size:10px;color:#3f504d;pointer-events:none;line-height:13px}
.ru-map12 .status{position:absolute;top:calc(var(--map-mid) - 24px);left:var(--map-x);transform:translateX(-50%);width:max-content;max-width:65%;padding:11px 15px;font-size:14px;font-weight:600;text-align:center}
.ru-map12 .status button{color:var(--map-red);margin:auto}
.ru-map12.small .tools{top:var(--map-tools,calc(129px + env(safe-area-inset-top)));right:max(12px,env(safe-area-inset-right));transform:none;gap:7px}
.ru-map12.small .tools button{height:44px;width:44px;border-radius:14px}
.ru-map12.small .labels button{font-size:12px;gap:5px}
.ru-map12.small .labels .selected{font-size:13px;gap:6px}
.ru-map12.small .bubble{padding:9px 12px}
.ru-map12.small .tear{width:42px;height:42px}
.ru-map12.small .badge{width:22px;height:22px}
.ru-map12.small .credit{bottom:auto;top:var(--map-credit);left:8px;right:auto;font-size:9px;padding:1px 5px;border-radius:5px}
.ru-map12.short .zoom{display:none}
.ru-map12.small.compactPin .labels .selected{gap:3px}
.ru-map12.small.compactPin .tear{width:29px;height:29px;border-radius:50% 50% 5px}
.ru-map12.small.compactPin .tear svg{width:16px;height:16px}
.ru-map12.small.compactPin .bubble{font-size:12px;line-height:16px;padding:6px 10px}
.ru-map12 .labelText{padding:3px}
.ru-map12 .tools>button,.ru-map12 .tools>div{box-shadow:0 2px 8px #1b2d4120,0 5px 18px #1b2d4115}
.ru-map12 .selected .tear{flex-shrink:0}
.ru-map12 .labels .badge{flex-shrink:0}
.ru-map12 .credit{font-weight:500}
.ru-map12.small .credit{max-width:calc(100% - 74px);white-space:nowrap;font-size:8.8px;letter-spacing:-.12px}
.ru-map12 .tools button:focus-visible,.ru-map12 .labels button:focus-visible{outline-offset:0;border-radius:10px}
.ru-map12 .status{pointer-events:none}
.ru-map12 .status button{pointer-events:auto}
@media (prefers-reduced-motion:reduce){.ru-map12 *{transition:none!important;animation:none!important}}
`
