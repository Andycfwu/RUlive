"""South datasets. Verified range responses, resumable. Run from anywhere."""
from pathlib import Path
import datetime, hashlib, subprocess, csv, time, concurrent.futures as cf, os
here=Path(__file__).resolve().parent
tiles={'H8D12.laz':461503743,'I8C9.laz':415012939,'H8D12_NE.tif':209722291,'I8C9_NW.tif':209722291}
urls={k:('https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/NJ_NE6County_B23/NJ_NE6Co_2_B23/LAZ/USGS_LPC_NJ_NE6County_B23_' if k.endswith('laz') else 'https://njogis-imagery.s3.amazonaws.com/2025/cog/') +k for k in tiles}
urls['grid.json']='https://services2.arcgis.com/XVOqAjTOJ5P6ngMu/arcgis/rest/services/NJ_Statewide_Ortho_Grid_2025_6in/FeatureServer/0/query?geometry=508300,614500,511600,615800&geometryType=esriGeometryEnvelope&inSR=6527&spatialRel=esriSpatialRelIntersects&outFields=Tile_Name_&returnGeometry=true&f=json'
def part(k,i,j):
 f=here/(k+'.'+str(i)+'.tmp')
 if f.exists() and f.stat().st_size==j-i:return f
 for n in range(5):
  r=subprocess.run(['curl','-fLsS','-D','-','--max-time','200','--range',f'{i}-{j-1}','--max-filesize',str(j-i),urls[k],'-o',str(f)],stdout=subprocess.PIPE)
  if r.returncode==0 and f.stat().st_size==j-i and f'content-range: bytes {i}-{j-1}/{tiles[k]}' in r.stdout.decode().lower():return f
  print('retry',k,i,r.stdout[:400],flush=True)
  f.unlink(missing_ok=True); time.sleep(2**n)
 raise RuntimeError((k,i,j))
if __name__=='__main__':
 with cf.ThreadPoolExecutor(8) as pool:
  tasks={k:[pool.submit(part,k,i,min(i+16000000,size)) for i in range(0,size,16000000)] for k,size in tiles.items() if not (here/k).exists()}
  if not (here/'grid.json').exists():subprocess.run(['curl','-fLsS','--retry','3',urls['grid.json'],'-o',str(here/'grid.json')],check=True)
  for k,fs in tasks.items():
   tmp=here/(k+'.partial')
   with tmp.open('wb') as out:
    for f in fs:out.write(f.result().read_bytes())
   assert tmp.stat().st_size==tiles[k]
   tmp.rename(here/k)
   for f in fs:f.result().unlink()
   print(k,'complete',flush=True)
 with (here/'south.csv').open('w') as out:
  w=csv.writer(out);w.writerow(['file','bytes','sha256','retrieved_utc','url'])
  for k,url in urls.items():
   p=here/k
   with p.open('rb') as f:sha=hashlib.file_digest(f,'sha256').hexdigest()
   w.writerow([k,p.stat().st_size,sha,datetime.datetime.fromtimestamp(p.stat().st_mtime,datetime.timezone.utc).date(),url])
