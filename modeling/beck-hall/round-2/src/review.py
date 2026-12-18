"""Local review board. Index only generated browser captures."""

from data import *
from PIL import Image

out = ROOT / "previews"
views = {
    'FullNotch':'Dining end', 'Sill':'SE wall close-up', 'Notch':'Both returns',
    'Lower':'Descent', 'High':'NE entrance', 'Left':'Left jamb', 'Right':'Right jamb',
    'Fork':'Business approach','Approach':'Upper terrace','Wall':'Capped wall',
    'Address':'Address','Entry':'Glazed bank','Slots':'NE run','Bank':'Slot heads',
    'FieldEnd':'SW return','Field':'Field wall','Base':'Low base','Hedge':'Three tiers',
    'Reveal':'Pale recesses','Grazing':'Blind depth','Roof':'R04','Step':'Stepped name',
    'End':'NW end','Aerial':'Roof fields'
}
audit={'High','Left','Right','Bank','FieldEnd','FullNotch'}
assert set(views)==set(json.loads((out/'cameras.json').read_text()))|audit
md="""# Beck Hall 4145 · Exterior pairs

[Comparison slider](Compare.html) · [Lateral pass](Motion.webp) · [Sections](Sections.png) · [Overlay](Overlay.png) · [Handoff](../HANDOFF.md)

Both columns are Chromium WebGL. Audit pairs use the Round 5 viewer, original Round 6 neighbors and unchanged lighting at 1024 × 640. Datum and exposed skirts at the SE end indicate missing host terrain. Local pairs use identical illustrative daylight and preview grade at 1200 × 750. The SE approach has no imported path. The first four pairs swap the **whole** candidate for the complete trial, with identical lighting and terrain in each pair. The two survey drawings are offline illustrations.

| View | Context | Left | Right |
| --- | --- | --- | --- |
"""
opts=''
n=0
for is_trial in (True,False):
    for key,title in views.items():
        if is_trial and key not in ('FullNotch','Sill','Notch','Lower'):
            continue
        n+=1
        a,b=(key,'Trial-'+key) if is_trial else ('Before-'+key,key)
        left,right=('Candidate','Door study only') if is_trial else ('Round 1','Round 2')
        context='Audit' if key in audit else 'Local'
        for k in (a,b):
            with Image.open(out/(k+'.png')) as im:
                assert im.size==((1024,640) if key in audit else (1200,750))
                im.verify()
        md+=f'| {title} | {context} | [{left}]({a}.png) | [{right}]({b}.png) |\n'
        opts+=f'<option value="{a}|{b}" data-left="{left}" data-right="{right}" data-scene="{context}">{n:02} · {title} · {context}{" · Test door" if is_trial else ""}</option>'
(out / "README.md").write_text(md)
(out / "Compare.html").write_text(
    """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>Beck Hall · 4145</title><style>
body{font:16px system-ui;color:#203947;background:#faf8f2;margin:auto;padding:2vw;width:min(94vw,1120px)}
header,footer,nav{display:flex;gap:1em;flex-wrap:wrap;align-items:center;justify-content:space-between}
small,a{color:#913e32}small{font-weight:700;letter-spacing:.09em}h1{margin:.15em 0;font-size:clamp(22px,3vw,34px)}
select{padding:10px;font:inherit;max-width:100%;background:white;color:inherit;border:1px solid #b6bdc1}
figure{position:relative;aspect-ratio:1.6;margin:1em 0;overflow:hidden}
img{position:absolute;width:100%;height:100%;inset:0}
#base{clip-path:inset(0 calc(100% - var(--cut)) 0 0)}
i{position:absolute;left:var(--cut);height:100%;border-left:2px solid white}
input{flex:1;min-width:60px;accent-color:#983a2f}
nav{justify-content:start;border-top:1px solid #ddd6cd;padding:1em 0}
</style>
<header><div><small>LIVINGSTON &nbsp; / &nbsp; 4145 &nbsp; / &nbsp; ROUND 2</small><h1>Beck Hall</h1></div>
<select aria-label="View">"""
    + opts
    + """</select></header>
<figure style="--cut:64%"><img id=detail alt="Exterior study"><img id=base alt="Left comparison"><i></i></figure>
<footer><strong id="left"></strong><input type=range aria-label="Left view visible" value=64><strong id="right"></strong></footer>
<p id="note"></p><p>The SE brick bay marks an unresolved opening. Only the door study includes a lower pad. Current signs and threshold heights need field confirmation.</p>
<nav><a href="Motion.webp">Low lateral pass</a><a href="Sections.png">Landing sections</a><a href="Overlay.png">Roof overlay</a><a href="../ties.csv">Proposed ties</a><a href="../PHOTOS_NEEDED.md">Field list</a></nav>
<script>
const q=s=>document.querySelector(s),v=q('select'),r=q('input');
v.onchange=()=>{const o=v.selectedOptions[0].dataset,[a,b]=v.value.split('|');
q('#detail').src=b+'.png';q('#base').src=a+'.png';
q('#left').textContent=o.left;q('#right').textContent=o.right;
q('#note').textContent=o.scene==='Audit'?'Round 5 audit lighting • 1024 × 640 • No host ground at the SE notch.':'Local daylight and illustrative grade • 1200 × 750 • Trees omitted for visibility.'};
r.oninput=()=>q('figure').style.setProperty('--cut',r.value+'%');
v.onchange();r.oninput();
</script></html>"""
)
with (ROOT / "SHA256SUMS").open("w") as f:
    for p in [
        ROOT / "model.glb",
        *sorted(f for f in out.iterdir() if f.is_file()),
        *sorted(ROOT.glob("*.csv")),
        *sorted(ROOT.glob("*.json")),
        *sorted(f for f in (ROOT/'src').iterdir() if f.is_file()),
    ]:
        print(sha(p), p.relative_to(ROOT), sep="  ", file=f)
print("Verified", n, "pairs")
