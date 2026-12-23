export const style=`
.ru-food{--f-accent:var(--ru-accent,#c81035);--f-ink:var(--ru-ink,#1a202a);--f-muted:#566171;--f-soft:#f0f2f5;--f-edge:#e2e6eb;color:var(--f-ink);background:var(--ru-panel,#fff);padding:18px 19px 7px;font:inherit;line-height:1.3;text-align:left;overflow-wrap:anywhere;overscroll-behavior:contain;scroll-padding:8px;container-type:inline-size}
.ru-food,.ru-food *{box-sizing:border-box}
.ru-food :is(button,a){appearance:none;margin:0;display:flex;align-items:center;justify-content:center;gap:7px;min-width:0;min-height:44px;border:none;padding:0;color:inherit;font:inherit;line-height:1.23;background:none;cursor:pointer;text-decoration:none;touch-action:manipulation;border-radius:10px}
.ru-food :is(button,a):focus-visible{outline:3px solid #155b9b;outline-offset:1px}
.ru-food svg{width:17px;height:17px;fill:none;stroke:currentColor;stroke-width:1.85;stroke-linecap:round;stroke-linejoin:round;flex:none}
.ru-food h2,.ru-food p{margin:0;padding:0}
.ru-food h2{font-size:21px;font-weight:760;letter-spacing:-.84px;line-height:1.09;margin:5px 0 4px}
.ru-food .food-change{letter-spacing:inherit;text-align:left;width:100%;line-height:1.09;justify-content:space-between;min-height:44px;margin:0}
.ru-food .food-change svg{background:var(--f-soft);width:26px;height:26px;padding:5px;border-radius:50%}
.ru-food .food-top,.ru-food .food-row,.ru-food .food-actions,.ru-food .food-options,.ru-food .food-item,.ru-food .food-note,.ru-food .food-tabs{display:flex;align-items:center;gap:10px}
.ru-food .food-top{min-height:21px;flex-wrap:wrap;gap:5px;justify-content:space-between;color:var(--f-accent);font-weight:780;font-size:10.5px;text-transform:uppercase;letter-spacing:1.45px}
.ru-food .food-top span{letter-spacing:.7px;font-size:10px;border-radius:6px;background:var(--f-soft);padding:4px 7px;color:var(--f-muted)}
.ru-food .food-top .food-demo{background:#feeef1;color:#a41031}
.ru-food .food-sub,.ru-food .food-date,.ru-food .food-note,.ru-food small,.ru-food .food-disabled{color:var(--f-muted);font-size:13px;font-weight:450;letter-spacing:0}
.ru-food .food-tabs{margin:13px 0 9px;gap:2px;background:var(--f-soft);padding:3px;border-radius:13px}
.ru-food .food-tabs button{flex:1;font-size:13px;font-weight:630;color:#424d5b}
.ru-food .food-tabs button[aria-pressed=true]{background:var(--ru-panel,#fff);box-shadow:0 1px 4px #20273520;color:var(--f-accent);font-weight:740}
.ru-food .food-body{margin:0 0 11px}
.ru-food .food-date{padding:3px 0 9px;font-weight:570}
.ru-food .food-note{align-items:flex-start;padding:9px 0;line-height:1.4}
.ru-food .food-note svg{margin-top:1px}
.ru-food .food-item,.ru-food .food-choice{border-top:1px solid var(--f-edge)}
.ru-food .food-item{padding:9px 0}
.ru-food .food-label{font-size:14px;font-weight:650;line-height:1.23;text-align:left}
.ru-food small{display:block;font-size:12px;margin-top:3px}
.ru-food .food-tile{display:grid;place-items:center;width:34px;height:34px;border-radius:9px;background:var(--f-soft);color:#37404f}
.ru-food .food-actions>*{flex:1}
.ru-food .food-primary,.ru-food .food-soft,.ru-food .food-disabled{background:var(--f-soft);padding:6px 10px;border-radius:12px;font-size:14px;font-weight:680}
.ru-food .food-disabled{font-size:12.5px;font-weight:540;padding:12px;text-align:center}
.ru-food .food-primary{color:white;background:var(--f-accent)}
.ru-food .food-transit,.ru-food .food-text{color:var(--f-accent);font-size:13px;font-weight:670}
.ru-food .food-transit{width:100%;margin-top:3px}
.ru-food .food-text{padding:0 6px}
.ru-food .food-approx{text-align:center;margin:1px 0 0;font-size:11px}
.ru-food .food-row{width:100%;padding:13px 3px;justify-content:flex-start}
.ru-food .food-row svg:last-child{margin-left:auto}
.ru-food .food-options{margin:0 0 8px 28px}
.ru-food .food-options button{flex:1}
.ru-food h2+.food-choice{margin-top:16px}
@container (max-width:315px){.ru-food .food-top{font-size:9.5px;letter-spacing:.85px}.ru-food h2{font-size:21px}.ru-food .food-tabs button{font-size:12px}.ru-food .food-actions>*{padding:5px;font-size:13px}}
@container (max-width:275px){.ru-food .food-top{gap:3px}.ru-food .food-top span{padding:3px 4px;font-size:9px}}
@media(max-width:800px){
 .ru-food{padding:13px 16px 7px}
 .ru-food .food-tabs{margin:6px 0}
 .ru-food .food-item{padding:7px 0}
 .ru-food .food-body{margin-bottom:7px}
 .ru-food .food-transit{margin-top:4px}
 .ru-food .food-top{min-height:21px}
 .ru-food h2{margin:1px 0}
}
@media(max-height:760px) and (max-width:800px){
 .ru-food{padding:7px 13px 3px}
 .ru-food .food-tabs{margin:3px 0;padding:2px}
 .ru-food .food-item{padding:5px 0;min-height:36px}
 .ru-food .food-item small,.ru-food .food-item .food-tile{display:none}
 .ru-food .food-body{margin-bottom:5px}
 .ru-food .food-transit{margin-top:1px}
 .ru-food .food-top{min-height:18px}
 .ru-food h2{font-size:18px;margin:0}
 .ru-food .food-label{font-size:13px}
}
@media(hover:hover){.ru-food button:hover,.ru-food .food-soft:hover{background:#f6f7fa}.ru-food .food-primary:hover{background:#a50c2c}}
@media(prefers-reduced-motion:reduce){.ru-food *{transition:none;scroll-behavior:auto}}
`
