"""Extract selected connected components from batched older geometry.

Never infer real-world presence from a node name. Component heights are the
lowest visible mesh vertex, except for lamp heads which use the local floor.
"""
from site8 import *
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def split(t):
    pts,ix=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    a=ix.ravel();b=np.roll(ix.reshape(-1,3),1,axis=1).ravel()
    n,lab=connected_components(coo_matrix((np.ones(len(a)),(a,b)),shape=(len(pts),)*2),directed=False)
    for ids in np.split(np.argsort(lab),np.cumsum(np.bincount(lab))[:-1]):yield pts[ids]
def inputs():
    return geom(lambda n:n in ['Trees / Trunks','Trees / Southern stems','Furniture / Disc lights','Furniture / Bins','Furniture / B courtyard benches','Furniture / C courtyard benches','Furniture / Pots'] or n.startswith('Furniture / 4160') or re.search('Furniture / [BC] table',n),out/'Livingston.glb')
def extract(f):
    groups=defaultdict(list)
    for n,t in inputs():groups[n].append(t)
    for n,ts in sorted(groups.items()):
        found=[]
        for t in ts:
            if '4160' in n or 'table' in n:
                label=re.sub('_.$','',n.split('4160 ')[1]).replace('_',' ') if '4160' in n else 'table group'
                found=[(label,np.concatenate(ts).reshape(-1,3))]
                break
            if 'benches' in n:
                legs,slats=map(lambda t:list(split(t)),ts)
                seeds=np.array([s.mean(0) for s in slats])
                count,lab=connected_components(cKDTree(seeds).sparse_distance_matrix(cKDTree(seeds),.25),directed=False)
                for i in range(count):
                    sel=[s for j,s in enumerate(slats) if lab[j]==i]
                    assert len(sel)==5
                    mid=np.concatenate(sel).mean(0)
                    feet=sorted(legs,key=lambda c:np.linalg.norm(c.mean(0)-mid))[:2]
                    found.append(('bench',np.concatenate(sel+feet)))
                break
            for c in split(t):
                h=c[:,2];bottom=h.min();top=h.max()
                if 'Trees' in n and len(c)==14 and np.linalg.norm(c[h<bottom+.001,:2].mean(0)-c[h>top-.001,:2].mean(0))<.01:
                    found.append(('trunk',c))
                if 'Bins' in n and top-bottom>1:found.append(('bin',c))
                if 'Pots' in n and abs(top-bottom-.86)<.01:found.append(('planter',c))
                if 'Disc lights' in n and len(c)==28:found.append(('disc lamp head',c))
        for label,c in found:
            q=(c[:,:2].min(0)+c[:,:2].max(0))*.5
            h=min(c[:,2])
            if label=='disc lamp head':h=f.sample(q)[0]
            assert np.isfinite(h), (label,q)
            yield n,label,q,h
