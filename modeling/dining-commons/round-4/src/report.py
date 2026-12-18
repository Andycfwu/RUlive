from pathlib import Path
from PIL import Image,ImageChops,ImageStat
import csv,json,struct,hashlib
def info(p):
 b=Path(p).read_bytes();g=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
 print(p,g['nodes'][0]['name'],len(b),sum(g['accessors'][v['indices']]['count']//3 for m in g['meshes'] for v in m['primitives']),len(g['materials']),len(g.get('images',[])),hashlib.sha256(b).hexdigest())
info('model.glb')
student=Path('site-study').exists()
if student:info('site-study/patio.glb')
elif Path('bridge/model.glb').exists():info('bridge/model.glb')
html="""<!doctype html><meta charset=utf-8><title>Livingston · matched inspection</title><style>body{background:#14242b;color:#fafafa;margin:4%;font:16px system-ui}h1{font-weight:500}h2{margin-top:3rem}section{display:flex;flex-wrap:wrap;gap:1%}figure{margin:0;width:49%}img{width:100%;margin-top:.6rem}figcaption{font-size:14px;color:#dbc8a9}a{color:white}</style><h1>Livingston &nbsp; / &nbsp; """+('4160' if student else '4176 + link')+"""</h1>Round 7 · expanded master · paired cameras in metres · open any frame for full size."""
path=Path('previews')
names=['patio','oblique','oblique2','beam','brick-detail','wrap','reverse','service-detail','roof','club-near','club-detail','carr','avenue','arcade','dining','stair','bridge-nw','bridge-se','joint-lsc','joint-din']
for key in sorted(json.load(open('cameras.json')),key=lambda k:names.index(k) if k in names else 99):
 imgs=[]
 for mode,label in [('before','Expanded baseline'),('after','Architecture' if student else 'Hosts and removable link'),('site','Proposed court with preview lawn mask'),('hall','New hosts · bridge off')]:
  f=path/(mode+'-'+key+'.png')
  if not f.exists():continue
  im=Image.open(f).convert('RGB')
  assert im.size==(1024,640) and max(ImageStat.Stat(im).stddev)>9
  if not imgs:ref=im
  print(f,round(sum(ImageStat.Stat(ImageChops.difference(ref,im)).mean)/3,3))
  imgs.append(f'<figure><a href="{f.name}"><img loading=lazy src="{f.name}"></a><figcaption>{label}</figcaption></figure>')
 if imgs:html+='<h2>'+key.replace('-',' ').title()+'</h2><section>'+''.join(imgs)+'</section>'
(path/'index.html').write_text(html)
