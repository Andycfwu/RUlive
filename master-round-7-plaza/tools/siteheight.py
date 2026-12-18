from core import *
def staged():
 layers=json.loads(Path('build/ground.json').read_text());ts=[]
 for name,a in layers.items():
  p=en(np.fromfile(D/a['POSITION'],'<f').reshape(-1,3).astype(float))
  ix=np.fromfile(D/a['indices'],'<u4').reshape(-1,3)
  ts.append((name,p[ix]))
 ts.extend((n,en(a['POSITION'])[i]) for n,a,i in glb(host,lambda n:surface(n) and n not in layers))
 return Ground(ts)
if __name__=='__main__':
 g=staged()
 for a in range(-85,60,10):
  print(a,[round(float(g.hit(C+unit(a)*r)[0]),2) for r in [12.75,13.11,13.48,14,14.5,15,15.3,16,17]])
 for q in [(255.2,628.7),(251.7,636.9),(243,625),(223,624),(205,620),(238,626),(227,670),(215,680),(199,691),(250,652),(262,664),(275,681),(281,616),(291,602),(243,620),(222,605),(219,601),(208,599),(278,607),(283,604),(280,601),(282,590),(299,592),(306,597),(315,599)]:
  h,n=g.hit(q);print(q,round(h,2),n)
