from core import *
import shapely as sh,struct,sys
import sample,grid
from collections import defaultdict
def decode(f):
    b=f.read_bytes()
    magic,version,size,n,typ=struct.unpack_from('<4sIII4s',b)
    assert magic==b'glTF' and size==len(b) and version==2
    d=json.loads(b[20:20+n]);assert list(d['nodes'][0])==['mesh','name'] and len(d['nodes'])==1
    def attr(i):
        a=d['accessors'][i]
        return np.frombuffer(b,dtype={5123:'<u2',5126:'<f4',5125:'<u4'}[a['componentType']],offset=28+n+d['bufferViews'][i]['byteOffset'],count=a['count']*(3 if a['type']=='VEC3' else 1)).reshape(-1,3)
    return attr(0).astype(float),attr(1),attr(2).astype(int)
def check():
    records=read(O/'assets.json')
    assert len(set((a['id'],a['lod']) for a in records))==len(records)
    keys={k for k,r in cells().items() if r['status']!='excluded'}
    edges={};results=[];boundary=[]
    for r in records:
        path=O/r['path']
        assert path.stat().st_size==r['bytes'] and sha(path)==r['sha256']
        pos,norm,inds=decode(path)
        assert np.isfinite(pos).all() and np.isfinite(norm).all() and np.allclose(np.linalg.norm(norm,axis=1),1,atol=1e-6)
        e=pos[:,0]+155235;n=187849-pos[:,2];h=pos[:,1]+35
        k=r['cells'][0];lod=r['lod'];w,s,b,t=bounds(k)
        assert r['bounds']==[min(e),min(n),max(e),max(n)]
        assert min(e)>=w and max(e)<=b and min(n)>=s and max(n)<=t
        tri=pos[inds]
        a=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        assert (a[:,1]>0).all()
        area=float(a[:,1].sum()/2)
        box=sh.box(w,s,b,t)
        target=box.difference(sample.owner()).area
        results.append([k,lod,len(pos),len(inds),round(area,6),round(target,6),round(area-target,6),round(float(np.max(np.linalg.norm(a[:,[0,2]],axis=1)/a[:,1])),4)])
        all_edges=inds[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
        src=np.stack([e,n,h],1)
        exterior=np.zeros(len(all_edges),bool)
        for face,mask in [('W',e==w),('E',e==b),('S',n==s),('N',n==t)]:
            use=mask[all_edges].all(1)
            exterior|=use
            a1,a2=all_edges[use].T
            axis=n if face in 'WE' else e
            start=np.where(axis[a1]<axis[a2],a1,a2);end=np.where(axis[a1]<axis[a2],a2,a1)
            seq=np.argsort(axis[start])
            edges[k,lod,face]=np.c_[axis[start],axis[end],h[start],h[end],norm[start],norm[end]][seq]
        if sample.owner().intersects(box):
            internal=np.sort(all_edges[~exterior],axis=1)
            segments,cnt=np.unique(internal,axis=0,return_counts=True)
            assert max(cnt)<=2
            segments=segments[cnt==1]
            if len(segments):
                ends=src[segments]
                pts=np.vstack([ends[:,0],ends[:,1],ends.mean(axis=1)])
                z,d=grid.outer(pts[:,:2])
                dz=pts[:,2]-z
                for point,dist,delta in zip(pts,d,dz):
                    boundary.append([k,lod,*np.round(point,6),round(dist,6),round(delta,6)])
    lines=[];bad=[]
    for k in sorted(keys):
        x,y=map(int,k.split('_'))
        for neighbor,f1,f2 in [(f'{x+1}_{y}','E','W'),(f'{x}_{y+1}','N','S')]:
            if neighbor not in keys:continue
            for a,b in [(0,0),(1,1),(1,0),(0,1)]:
                l=edges.get((k,a,f1),np.empty((0,10)))
                r=edges.get((neighbor,b,f2),np.empty((0,10)))
                same=np.array_equal(l[:,:2],r[:,:2])
                gap=float(np.max(abs(l[:,2:4]-r[:,2:4]),initial=0)) if same else None
                nd=float(np.max(abs(l[:,4:]-r[:,4:]),initial=0)) if same else None
                rec=[k,neighbor,a,b,len(l),len(r),same,gap,nd]
                lines.append(rec)
                if not same or gap>1e-6 or nd>1e-5:bad.append(rec)
    table(B/'checks/seams.csv','first second lodA lodB edgesA edgesB equal_xy max_H_gap normal_delta',lines)
    table(B/'checks/mesh.csv','key lod vertices triangles projected_m2 expected_m2 difference_m2 steepest_ratio',results)
    table(B/'checks/perimeter.csv','key lod E N H horizontal_distance_m GEO_minus_nearest_R8_m',boundary)
    print('adjoining',len(lines),'mismatches',len(bad),bad[:5])
    assert not bad and len(lines)>0
    assert max(abs(r[-2]) for r in results)<.005
    print('area errors',sorted(results,key=lambda r:-abs(r[-2]))[:3])
    print('boundary',len(boundary),np.percentile(np.abs(np.array([a[-2:] for a in boundary])),[50,95,100],axis=0))
    print(sorted(boundary,key=lambda a:-abs(a[-1]))[:5])
if __name__=='__main__':check()
