from pathlib import Path
import sys
base=Path('previews')
text="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>RuLive · field comparison</title>
<style>body{max-width:1480px;margin:auto;padding:4vw;background:#f6f4ef;color:#16343b;font:16px/1.45 system-ui}h1{letter-spacing:-.05em;font-size:clamp(30px,5vw,60px);margin:.35em 0}small{color:#ac402f;letter-spacing:.15em}article{display:grid;grid-template-columns:1fr 1fr;gap:1em}img{width:100%}figure{margin:0}h2{border-top:1px solid #b7b7af;padding-top:1em}a{color:#146759}@media(max-width:640px){article{grid-template-columns:1fr}}</style><small>RULIVE &nbsp;/&nbsp; LIVINGSTON &nbsp;/&nbsp; ROUND 7</small><h1>"""+sys.argv[1]+"""</h1>Matched browser cameras • Previous delivery and photo revision. Preview context is excluded. <a href="HANDOFF.md">Handoff</a>"""
for key in sys.argv[2:]:
 text+='<h2>'+key+'</h2><article>'
 for pre in ['Before-','']:
  p=base/(pre+key+'.png')
  if p.exists():text+=f'<figure><figcaption>{"Previous" if pre else "Revision"}</figcaption><a href="{p}"><img src="{p}" alt="{key}"></a></figure>'
 text+='</article>'
for key in ['Overlay','Controls','Floors','Sections','Wings']:
 p=base/(key+'.png')
 if p.exists():text+=f'<h2>{key} · analytical drawing</h2><a href="{p}"><img src="{p}" alt="{key}"></a>'
Path('index.html').write_text(text+'</html>')
