from controls import *
from html import escape
sets=[
 ('Court','Tillett • one camera, two targets','Views start at the same point beside the island. The brick branch reaches a recessed study. The light branch reaches framed infill.',[
 ('Brick','Left • two tiers above the brick approach'),('Light','Right • glass under a single row'),('Fork','Shared view of the split'),('Entry','Return and piers along the lighter path'),('BrickBack','Looking out from the brick recess'),('LightBack','Looking out from behind the F106 pier line')]),
 ('Signed','The signed axis','Daylight is documented. The signs, pier stations and through alignment are trial placements. No passage floor is included.',[
 ('Court','F109 • upper and lower inscriptions'),('Loop','F020 • reverse from the loop'),('Behind','Inside the study looking toward the loop'),('Reverse','Looking back toward the court'),('Sign','Raised lettering and reveal depth'),('Detail','Brick bond and window returns')]),
 ('Wings','Independent wing checks','Aerial geometry constrains height. Glazing on hidden elevations and solid backing represent provisional envelopes.',[
 ('Towers','Towers • lower grade and raised crown'),('East','East • service-side facets'),('Elbow','Elbow • back of the joint'),('Bside','B • segmented east side'),('West','F103 • south circle'),('Quads','Quads • independent high end'),('Link','Thin link from the west'),('LinkEast','Thin link from the east')]),
 ('Mass','Blockout and detailed candidate','Each pair uses identical sky, grade, lens and position. The blockout is a private comparison.',[(p+n,l+' • '+n) for n in ['Brick','Light','Court','Towers','Quads','Aerial'] for p,l in [('Block-','Blockout'),('','Detailed')]]),
 ('Plates','Survey plates','These are analytical drawings. Open each at full resolution for control labels and coordinate axes.',[(p,p) for p in ['Overlay','Floors','Controls','Sections','Wings']])]
s="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>4153 · Lucy Stone Hall</title>
<style>*{box-sizing:border-box}body{margin:0 auto;padding:4vw;max-width:1560px;background:#f4f3ee;color:#1d3038;font:16px/1.45 system-ui,sans-serif}small{color:#95311e;font-weight:700;letter-spacing:.13em}h1{font-size:clamp(36px,6vw,80px);letter-spacing:-.06em;margin:.15em 0}h2{font-size:28px;letter-spacing:-.03em;margin:0}p{max-width:75ch}nav{display:flex;gap:1em;flex-wrap:wrap}a{color:#136560;text-underline-offset:4px}section{margin-top:3em;padding-top:1.5em;border-top:1px solid #c1c7bf}article{display:grid;gap:1.5em;grid-template-columns:repeat(auto-fit,minmax(min(460px,100%),1fr))}figure{margin:0}img{width:100%;display:block}figcaption{padding-top:.6em;font-size:.94em;font-weight:600}input{width:min(100%,720px)}#sweep{max-width:900px}</style>
<small>RULIVE &nbsp; / &nbsp; LIVINGSTON &nbsp; / &nbsp; 4153 &nbsp; / &nbsp; ROUND 1</small><h1>Lucy Stone Hall</h1>
<p>Standalone browser review · 17 December 2026. Paving colors and interpolated ground are registration aids. No Tillett model or site assets are included in the export.</p><nav>"""
s+=''.join(f'<a href="#{k}">{k}</a>' for k,*_ in sets)+'<a href="#Motion">Motion</a><a href="HANDOFF.md">Handoff</a></nav>'
for k,title,note,items in sets:
 s+=f'<section id="{k}"><h2>{title}</h2><p>{note}</p><article>'
 for n,l in items:
  p=f'previews/{n}.png'
  assert (R/p).is_file()
  s+=f'<figure><a href="{p}"><img loading="lazy" alt="{escape(l)}" src="{p}"></a><figcaption>{escape(l)}</figcaption></figure>'
 s+='</article></section>'
s+='''<section id="Motion"><h2>Frame and pier check</h2><p>Drag across seven browser captures spaced 90 mm apart. The camera keeps its target on the return.</p><img alt="Moving along the glass" id="sweep" src="previews/Move3.png"><label>Camera position<br><input type="range" min="0" max="6" value="3" oninput="document.getElementById('sweep').src='previews/Move'+this.value+'.png'"></label></section></html>'''
(R/'index.html').write_text(s)
