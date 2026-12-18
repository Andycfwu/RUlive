from frame import *
# Private proxy in building axes. No site mesh gets written to either Blender or glTF.
xs=sorted(set([float(i) for i in range(-140,225,5)]+[39,40.5,40.75,41,51.5,51.75,52,53,79.35]+[a[0] for a in legs]))
ys=sorted(set([float(i) for i in range(-140,225,5)]+[1,2,21,26,44.15,45.35]+[a[1] for a in legs]))
def preview(x,y):
    if ROAD[0]<=x<=ROAD[1]:return road(y)
    h=grade(x,y)
    if 15<x<26 and 44<=y<=45.4:h=ENTRY-.018
    return h
vertices=[];indices=[[] for i in range(5)]
for j,y in enumerate(ys):
    for i,x in enumerate(xs):
        h=preview(x,y)
        vertices.extend([x,y,h])
        if not i or not j:continue
        m=(xs[i-1]+x)/2;n=(ys[j-1]+y)/2
        k=0 if 41<m<51.5 else 1 if 40.75<m<51.75 else 2 if -6<m<89 and -10<n<110 else 3
        a=j*len(xs)+i;b=a-len(xs)
        indices[k].extend([b-1,b,a,b-1,a,a-1])
for y in np.arange(-70,123,6):
    a=len(vertices)//3
    for x,t in [(46.20,y),(46.30,y),(46.30,y+2.9),(46.20,y+2.9)]:vertices.extend([x,t,road(t)+.022])
    indices[4].extend([a,a+1,a+2,a,a+2,a+3])
(R/'.work/context.json').write_text(json.dumps(dict(vertices=vertices,indices=indices,O=O.tolist(),A=A.tolist()),default=float))
