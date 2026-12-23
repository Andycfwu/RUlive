"""Summarize measured coverage and detect peer drift without modifying assets."""
from network import *
from html import escape
from PIL import Image,ImageDraw,ImageFont
import platform
def gallery():
 views=data(P/'views.json');records=views['records'];t=table(P/'compare.csv')
 ids=list(dict.fromkeys(r['id'] for r in records))
 page=['''<!doctype html><meta charset="utf-8"><title>RuLive • Generated buildings</title>
 <meta name="viewport" content="width=device-width,initial-scale=1">
 <style>body{max-width:1400px;margin:auto;padding:3vw;background:#f6f4ef;color:#162b34;font:16px/1.5 system-ui}h1{font-size:clamp(32px,5vw,58px);line-height:1.1;margin:.3em 0}
 h2{font-size:21px;margin:0}section{border-top:1px solid #bdc6c7;padding:22px 0}p{max-width:80ch;margin:8px 0 18px}article{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(300px,100%),1fr));gap:12px}img{width:100%;display:block;margin-bottom:6px}a{color:#a12928}b{color:#9c2d27;letter-spacing:.1em;font-size:13px}small{font-size:14px;color:#466272}</style>
 <b>RULIVE &nbsp; / &nbsp; GEN &nbsp; / &nbsp; ROUND 10</b><h1>One footprint at two distances</h1>
 <p>Matched cameras compare the same building. The first five lie entirely outside the old pilot squares. The ground is the nearby GEO mesh in neutral colors except where a labeled inspection plane isolates protected Livingston. Tile edges and reserved areas can show sky. Facades are illustrative. Roof differences use all available inset class 6 bins, including fitting data.</p>
 <p><a href="compare.csv">Comparisons</a> &nbsp; <a href="returns.png">Roof and ground returns</a> &nbsp; <a href="evidence.jpg">Small structures</a> &nbsp; <a href="edges.csv">Terrain intersections</a> &nbsp; <a href="scores.csv">Held-out errors</a></p>''']
 board=Image.new('RGB',(1000,((len(ids)+1)//2)*204),'#f6f4ef');draw=ImageDraw.Draw(board)
 font=ImageFont.truetype('/System/Library/Fonts/Helvetica.ttc',15)
 for n,i in enumerate(ids):
  meta=next(r for r in t if r['id']==i and r['lod']=='1')
  matches={r['layer']:r for r in records if r['id']==i}
  title=escape(i+'  '+meta['name']);zone=meta['campus'].upper()
  label='GEO nearby mesh' if matches['0']['terrain'] else 'flat inspection plane'
  dist=' • '+meta['outside_m']+' m beyond pilot' if float(meta['outside_m'])>0 else ''
  page.append(f'<section><b>{zone}</b><h2>{title}</h2><p>{label}{dist} • LOD 1 roof median absolute difference {float(meta["median_abs"]):.2f} m across {meta["roof_bins"]} bins</p><article>')
  x=n%2*500;y=n//2*204
  draw.text((x+10,y+6),i+'    '+zone+'     /     LOD 0   /   LOD 1',fill='#1e3642',font=font)
  for l,key in [('r9','Round 9 nearby'),('0','Distant'),('1','Nearby'),('detail','Protected original')]:
   if l not in matches:continue
   file=matches[l]['file'];img=Image.open(P/file).convert('RGB')
   assert np.asarray(img).std()>5
   if l in ['0','1']:board.paste(img.resize((240,165)),(x+10+int(l)*242,y+32))
   page.append(f'<div><a href="{file}"><img src="{file}" alt="{title} {key}"></a>{key}</div>')
  page.append('</article></section>')
 save(P/'index.html','\n'.join(page).encode())
 b=io.BytesIO();board.save(b,'JPEG',quality=90);save(P/'overview.jpg',b.getvalue())
def report():
 gallery()
 edge=table(P/'edges.csv');contacts=table(OUT/'contacts.csv')
 scores=table(P/'scores.csv');markers=table(P/'markers.csv');graphrows=table(P/'graph.csv')
 assets=data(OUT/'assets.json');meta=data(OUT/'provenance.json')['buildings'];v=data(P/'validator.json')
 assert {r['sha256'] for r in assets}=={r['sha256'] for r in v} and not sum(x['errors']+x['warnings'] for x in v)
 reg={f['id']:metric(f) for f in data(REG/'buildings.geojson')['features'] if f['id'] in meta}
 by={}
 for c in [*centers,None,'total']:
  keys={i for i,d in meta.items() if c=='total' or d['campus']==c}
  by[c or 'unassigned']=dict(roof_rules=Counter(meta[i]['roof_rule'] for i in keys),multicell=sum(len(meta[i]['cells'])>1 for i in keys),holes=sum(len(p.interiors) for i in keys for p in sh.get_parts(reg[i])),multipart=sum(len(sh.get_parts(reg[i]))>1 for i in keys),contact_complete=len(keys-{r['id'] for r in edge if max(float(r[k]) for k in ['gap_0','gap_1'])>.002}),bins=sum(meta[i]['observations'] for i in keys),floor_samples=sum(int(r['n']) for r in scores if r['id'] in keys and r['metric']=='GEO_held_floor'))
 print(by['total'])
 stats={}
 for l in '01':
  e=[x for x in edge if x['lod']==l]
  m=[x for x in markers if x['lod']==l and x['type']=='terminal']
  a=[x for x in graphrows if x['lod']==l]
  def dist(k):
   x=[float(r[k]) for r in e]
   return [round(float(v),3) for v in [sum(x),np.median(x),np.quantile(x,.95),max(x)]]
  stats[l]=dict(triangles=dist('triangles'),bytes=dist('bytes'),perimeter=dist('metres'),checks=dist('samples'),terminal_inside=Counter(r['status'] for r in m if r['hit']=='True'),terminal_xy_obstacles=sum(bool(r['obstacle_xy']) for r in m),terminal_kit=sum(bool(r['kit_H']) for r in m),terminal_no_ground=sum(not r['ground'] for r in m),edge_buffer=Counter(r['status'] for r in a if r['type']=='edge' and float(r['buffer_hit_m2'])>0),route_hits=[r['way'] for r in a if r['type']=='route' and float(r['buffer_hit_m2'])>0])
  print(l,stats[l])
 changed=[];manifest_changes=[]
 # KIT also ships object-only revisions. Compare every applicable finish
 # filename and digest in the new manifest with the exact set consumed.
 kit_manifest=KIT/'assets.json'
 cells={k for r in assets for k in r['cells']}
 finishes={str(KIT/r['path']):r['sha256'] for r in data(kit_manifest) if r['id'].endswith(':finish') and r['cells'][0] in cells}
 for path in [OUT/'provenance.json',P/'network.json',P/'verification.json',P/'sources.json']:
  inputs=data(path)['inputs']
  for p,h in inputs.items():
   if p==str(kit_manifest) and pins[p]!=h and path.name=='verification.json':
    previous={f:v for f,v in inputs.items() if f.startswith(str(KIT)+'/') and f.endswith('.glb')}
    if previous==finishes:
     manifest_changes.append(dict(old=h,current=pins[p],same_finishes=len(previous)))
     continue
   if not Path(p).exists() or sha(Path(p).read_bytes())!=h:changed.append((path.name,p))
 print('Changed',changed[:5])
 dump(P/'summary.json',dict(inputs=pins,by_campus=by,stats=stats,kit_manifest_changes=manifest_changes,order=['sum','p50','p95','max'],changed=changed,platform=platform.platform(),python=sys.version,numpy=np.__version__,shapely=sh.__version__,outline_max_mm=max(float(r['outline_mm'])for r in contacts)))
 assert not changed
if __name__=='__main__':report()
