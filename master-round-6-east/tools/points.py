"""Read the original 3DEP classified returns in the two local windows.
Split before fitting. No elevations from the 1 m grid are used in the test zone."""
from common import *
import survey,laspy
def run():
 manifest=json.loads((terrain/'sources.json').read_text())
 pieces=[];info={}
 for tag in survey.tiles:
  f=survey.tilepath(tag)/(tag+'.laz')
  with f.open('rb') as stream:sha=hashlib.file_digest(stream,'sha256').hexdigest()
  assert sha==manifest[f.name]['sha256']
  n=0
  with laspy.open(f) as src:
   crs=src.header.parse_crs()
   assert crs.sub_crs_list[0].to_epsg()==6527 and 'NAVD88' in crs.name and 'Geoid18 (ftUS)' in crs.name
   for pts in src.chunk_iterator(800000):
    xy=(np.asarray(pts.x)*survey.US,np.asarray(pts.y)*survey.US)
    valid=np.zeros(len(pts),bool)
    for k in (4147,4153):
     a,b,c,d=polys[k].bounds
     valid|=(xy[0]>a-22)&(xy[0]<c+22)&(xy[1]>b-22)&(xy[1]<d+22)
    valid&=(np.asarray(pts.classification)==2)&~np.asarray(pts.withheld,dtype=bool)
    if valid.any():
     pieces.append(np.column_stack((xy[0][valid],xy[1][valid],np.asarray(pts.z)[valid]*survey.US)))
     n+=valid.sum()
  info[f.name]=dict(sha256=sha,returns=int(n))
  print(tag,n,flush=True)
 raw=np.vstack(pieces)
 test=np.random.default_rng(41474153).random(len(raw))<.20
 np.save(here/'build/train.npy',raw[~test]);np.save(here/'build/test.npy',raw[test])
 info.update(train=int(sum(~test)),test=int(sum(test)))
 (here/'assets/sources.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':run()
