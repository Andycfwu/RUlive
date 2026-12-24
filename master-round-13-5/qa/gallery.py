from pathlib import Path
import hashlib,json,html,os
D=Path(__file__).resolve().parents[1];build=hashlib.sha256((D/'proof/master.json').read_bytes()).hexdigest()[:12]
d=D/'proof'/build
Q=next(Path(a['packet']) for a in json.loads((D.parent/'modeling/round-13/assignments.json').read_text()) if a['id']=='QA')/'out/trial-1565b72d3ac6-1798067762767'
def img(path,alt):
 assert path.read_bytes()[:2]==b'\xff\xd8'
 src=os.path.relpath(path,D)
 return f'<figure><a href="{src}"><img loading="lazy" src="{src}" alt="{alt}"></a><figcaption>{alt}</figcaption></figure>'
a=['''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>RuLive · Five campuses</title><style>
body{margin:auto;max-width:1250px;padding:4vw;background:#f6f6f3;color:#1a222e;font:16px/1.5 system-ui}h1,h2{letter-spacing:-.046em;line-height:1.06;margin:.28em 0}h1{font-size:clamp(36px,6vw,84px)}h2{font-size:clamp(24px,3.5vw,44px)}p{max-width:71ch}b,figcaption{font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:#a2002a;font-weight:750}a{color:inherit;text-decoration:none}header{display:flex;gap:12px;align-items:center;justify-content:space-between;margin-bottom:18px}header a,nav a{border-radius:32px;padding:10px 17px;background:#c60336;color:white;white-space:nowrap;font-size:14px;font-weight:630}nav{display:flex;gap:8px;flex-wrap:wrap;margin:23px 0}nav a{background:#242a37}section{border-top:1px solid #ccc;padding:25px 0}article{display:grid;grid-template-columns:3.78fr 1fr;gap:15px;align-items:start}.pair{grid-template-columns:1fr 1fr}figure{margin:0}img{display:block;width:100%;border-radius:9px;box-shadow:0 6px 16px #0001}figcaption{margin:9px 0 16px;color:#525761}summary{cursor:pointer;font-weight:630;margin:10px 0}@media(max-width:700px){.pair{grid-template-columns:1fr}header{display:block}header a{display:inline-block;margin-top:9px}article{gap:6px}figcaption{font-size:10px}}</style>
<body><b>RuLive  /  Round 13.5  /  Local preview</b><h1>Five campuses in 3D</h1><p>Compare the same destinations in desktop Chromium and touch WebKit on the Mac. Select any image to see it at full size. Open a building in the running viewer to orbit and zoom.</p>
<nav><a href="http://127.0.0.1:4335/">Open map ↗</a><a href="phone.png">iPhone QR code</a><a href="#changes">Four facade repairs ↓</a></nav>''']
for i,zone,name in [('4152','Livingston','Lynton Towers'),('3880','Busch','Busch Dining Hall'),('3000','College Avenue','Old Queens'),('6432','Cook','Institute for Food, Nutrition &amp; Health'),('8313','Douglass','Douglass Library'),('4140','Livingston','Quad II · Building 1'),('3123','College Avenue','Student Activities Center'),('6024','Cook','Bartlett Hall')]:
 a.append(f'<section id="b{i}"><header><div><b>{zone}  /  {i}</b><h2>{name}</h2></div><a href="http://127.0.0.1:4335/?mode=3d&amp;building={i}">Explore in 3D ↗</a></header>')
 a.append('<article>'+img(d/f'mac-{i}-app.jpg','Desktop')+img(d/f'webkit-{i}-app.jpg','Phone simulation')+'</article></section>')
a.append('<section id="changes"><b>Street view and map distance</b><h2>Four facade repairs</h2><p>The returns use inferred window patterns. Exact openings and floor levels still need field confirmation. Cameras and neighboring selections match the earlier trial.</p></section>')
for i,n in [('4140','Quad II · Building 1'),('3123','Student Activities Center'),('6024','Bartlett Hall'),('3880','Busch Dining Hall')]:
 a.append(f'<section><h2>{n}</h2>')
 for tag,prefix in [('mid','v'),('grade','g')]:
  a.append('<article class=pair>'+img(Q/f'{prefix}1440-{i}-{tag}.jpg','13 · Trial')+img(d/f'mac-{i}-{tag}.jpg','13.5 · Local preview')+'</article>')
 a.append('</section>')
a.append(f'<p>Build {build} · Physical iPhone testing pending</p></body></html>')
(D/'review.html').write_text(''.join(a))
