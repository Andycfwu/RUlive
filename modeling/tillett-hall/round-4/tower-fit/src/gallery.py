from pathlib import Path
import shutil
p=Path('previews')
shutil.copyfile('../entry-e/previews/TowerAngle.jpg',p/'Before.jpg')
assert (p/'TowerAngle.json').read_bytes()==Path('../entry-e/previews/TowerAngle.json').read_bytes()
s="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>Tillett Hall · Tower approach</title>
<style>
*{box-sizing:border-box}body{max-width:1460px;margin:auto;padding:32px 4vw 8vh;background:#f7f6f1;color:#183444;font:16px/1.45 system-ui}
h1{letter-spacing:-.045em;font-size:clamp(28px,4vw,52px);margin:4px 0 16px}small{letter-spacing:.08em;color:#006e5e;font-weight:600}
nav{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:12px}button{color:#153947;background:#e2e7e5;padding:9px 13px;border:none;border-radius:6px;font:inherit;cursor:pointer}button[aria-pressed=true]{background:#006559;color:white}
img{display:block;width:100%;height:auto}a{color:inherit}section{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}h2{margin:1.7em 0 .4em;font-size:1.3em}figure{margin:0}figcaption{margin:.6em 0}
[hidden]{display:none!important}@media(max-width:680px){section{grid-template-columns:1fr}button{font-size:14px}}
</style><small>LIVINGSTON　 /　 4146　 /　 ENTRANCE E</small><h1>Tillett Hall from the Towers walk</h1>
<nav aria-label="Choose a comparison"><button aria-pressed=false>Previous</button><button aria-pressed=false>Revised building</button><button aria-pressed=true>With landscaping</button></nav>
"""
def image(name,alt):
    assert (p/(name+'.jpg')).exists()
    return f'<a href="{name}.jpg"><img src="{name}.jpg" alt="{alt}"></a>'
for i,(name,alt) in enumerate([('Before','Previous entrance E model'),('Bare','Revised tower on unchanged terrain'),('TowerAngle','Trial path, curb edges, shrubs and pines with localized shading')]):
    s+='<figure class="main"'+(' hidden' if i<2 else '')+'>'+image(name,alt)+f'<figcaption>{alt} · Same camera · 2304 × 1338</figcaption></figure>'
s+="""<script>
const buttons=[...document.querySelectorAll('button')],panels=[...document.querySelectorAll('.main')]
buttons.forEach((b,i)=>b.onclick=()=>buttons.forEach((a,j)=>{a.setAttribute('aria-pressed',i===j);panels[j].hidden=i!==j}))
</script><p>From Carr, turn left toward Lucy Stone or right to 53 Avenue E. Grass and the roundabout are ahead. The landscaped view tests an estimated rise of about 14 cm. Site work stays separate from the building export.</p>"""
for label,k,j,one,two in [('Paving study','UnderStudy','LeftStudy','Facing 53 Avenue E','Left turn toward Lucy Stone')]+[(t,k+'-prior',k+'-new','Previous','Revised') for t,k in [('Approach from Carr','Approach'),('Covered entrance','Portico'),('The left turn','Left'),('Reverse to Carr','Reverse')]]:
    s+=f'<h2>{label}</h2><section>'
    for n,cap in [(k,one),(j,two)]:
        s+=f'<figure>'+image(n,label+' · '+cap)+f'<figcaption>{cap}</figcaption></figure>'
    s+='</section>'
(p/'index.html').write_text(s+'<h2>Turn directions and towers</h2><a href="Plan.png"><img src="Plan.png" alt="Provisional turns from Carr"></a></html>')
