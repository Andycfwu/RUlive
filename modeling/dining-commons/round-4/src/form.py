from finish import *
# U SE, V NE. The registration edge is at the Student Center, not part of the hall.
end=-24.39
tip=2.435
q={i:list(a) for i,a in enumerate(uv)}
q[52]=[-tip,end];q[0]=[tip,end]
q[2]=[7.54,-34];q[5]=[13.76,-34];q[6]=[15.7,-34]
q[7]=[15.7,-27.81];q[8]=[23.3,-27.81];q[9]=[23.3,-37.38]
q[10]=list(uv[10]);q[11]=list(uv[11])
q[32]=[-23.94,-70.26];q[35]=[-23.94,-64.07]
ids=[0,1,2,*range(5,33),*range(35,47),47,48,49,50,51,52]
body=sh.set_precision(Polygon([q[i] for i in ids]),.000001)
assert body.is_valid
# Carr-side low roof, NW slope, upper stair, club lantern and remaining flat strip.
low=body.intersection(box(11.32,-120,33,-37.38))
shed=body.intersection(box(-40,-95.52,0,-27.81))
tower=body.intersection(box(-30,-72.74,-10.95,-62.98))
stair=body.intersection(box(15.7,-36.13,23.3,-27.81))
porch=body.intersection(box(-25,-27.81,-8.26,-21))
high=body-sh.union_all([shed,stair,low,porch,tower])
shed=shed-tower
def topst(x,y):return 39.445+.388*x
levels=[(low,lambda x,y:39.749),(high,lambda x,y:44.080),(shed,hroof),(tower,lambda x,y:51.773),(stair,topst),(porch,lambda x,y:39.88)]
def plane(poly,z,m,down=False):
 for g in sh.get_parts(poly):
  if g.area<.00001:continue
  rings=[np.array(r.coords[:-1]) for r in [orient(g).exterior,*orient(g).interiors]]
  pts=np.vstack(rings)
  for t in mapbox_earcut.triangulate_float64(pts,np.cumsum(list(map(len,rings)),dtype='uint32')).reshape(-1,3):
   face(m,[[x,y,z(x,y)] for x,y in pts[t[::-1] if down else t]])
def wedge(f,l,r,lo,hl,hr,m='Stone',i=-.29,o=0):
 if r-l<.0001 or min(hl,hr)<=lo:return
 a,b,c,d=[f.pt(x,y,lo) for x,y in [(l,o),(r,o),(r,i),(l,i)]]
 A,B,C,D=[[*p[:2],h] for p,h in zip((a,b,c,d),(hl,hr,hr,hl))]
 for v in [[a,b,B,A],[b,c,C,B],[c,d,D,C],[d,a,A,D],[A,B,C,D],[d,c,b,a]]:face(m,v)
def perimeters():
 for i,(poly,z) in enumerate(levels):
  for g in sh.get_parts(poly):
   if g.area<.01:continue
   ring=orient(g)
   for rr in [ring.exterior,*ring.interiors]:
    for a,b in zip(rr.coords,rr.coords[1:]):
     f=Run(a,b)
     if f.w<.005:continue
     m=f.a+f.u*f.w*.5
     j=next((j for j,(p,_) in enumerate(levels) if j!=i and p.contains(sh.Point(m+.0002*f.v))),None)
     if j!=None:
      h=levels[j][1](*m)
      if z(*m)<=h:continue
      base=min(levels[j][1](*np.array(v)) for v in [a,b])-.06
      yield f,i,None,base,z(*a),z(*b)
     else:
      assert body.boundary.distance(sh.Point(m))<.001
      k=next(k for k,l in zip(ids,ids[1:]+ids[:1]) if sh.LineString([q[k],q[l]]).distance(sh.Point(m))<.001)
      yield f,i,k,32.,z(*a),z(*b)
if __name__=='__main__':
 im=Image.open('.work/aerial.png').convert('RGBA')
 draw=ImageDraw.Draw(im,'RGBA')
 def px(p):return [(round((x+35)*12),round((5-y)*12)) for x,y in p]
 for i,(poly,z) in enumerate(levels):
  plane(poly,z,'Green' if i in (2,4,3) else 'Roof')
  for g in sh.get_parts(poly):
   draw.polygon(px(g.exterior.coords),['#ce874876','#ffffff88','#12876c80','#308bbbcc','#3176b077','#eeae7a66'][i],outline='white',width=2)
 for f,i,k,h,l,r in perimeters():
  print(i,k,*np.round([*f.a,*(f.a+f.u*f.w),l,r],2))
  wedge(f,0,f.w,h,l,r)
 draw.line(px(uv),'#fceb4c',2)
 draw.line(px([uv[0],q[0],q[52],uv[53],uv[0]]),'#ba123c',4)
 for i,v in enumerate(px(uv[:-1])):draw.text(v,str(i),fill='white',stroke_width=1,stroke_fill='black')
 im.save('previews/block-plan.png')
 save({},'.work/block.glb')
