"""Screen canopy candidates against the delivered environment. Class 1 is unclassified."""
from site8 import *
from scipy import ndimage as nd

def detect(f,cloud,reference,obstacles):
    g=np.load(work/'height.npz')
    a=cloud[cloud[:,3]==1]
    i,j=((975-a[:,1])*2).astype(int),((55+a[:,0])*2).astype(int)
    valid=(i<1320)&(j<1320)
    a,i,j=a[valid],i[valid],j[valid]
    h=a[:,2]-g['ground'][i,j]
    use=(h>2.3)&(h<27)
    a,h,i,j=a[use],h[use],i[use],j[use]
    tree=cKDTree(a[:,:2])
    can=np.zeros((1320,1320))
    np.maximum.at(can,(i,j),h)
    sm=nd.gaussian_filter(can,1.8)
    peaks=np.argwhere((nd.maximum_filter(sm,13)==sm)&(sm>2.65))
    peaks=peaks[np.argsort(-sm[tuple(peaks.T)])]
    old=cKDTree(obstacles)
    site=sh.union_all([poly for poly in sv.polys.values() if poly.intersects(sh.box(154930,187300,155650,188020))])
    keep=[]
    report=[]
    for i,j in peaks:
        q=np.array([j*.5-54.75,974.75-i*.5])
        if not (3<i<1317 and 3<j<1317):continue
        ids=tree.query_ball_point(q,3.25)
        dz=h[ids]
        median=np.median(dz)
        height=np.percentile(dz,98)
        spread=np.std(dz)
        local=a[ids,:2]-q
        # Only a cloud with angular coverage and depth can support a new crown.
        sectors=np.unique(np.floor(np.arctan2(*local.T)/np.pi*4)).size
        radii=np.sqrt(np.sum(local**2,1))
        radius=min(height*.34,np.percentile(radii,85)+.17)
        x,y=q
        ii,jj=round((975-y)/.15),round((55+x)/.15)
        pix=reference[:3,ii-11:ii+11,jj-11:jj+11].astype(float)
        r,gc,b=pix
        contrast=r.std();leaf=((2*gc-r-b)>10).mean()
        grade,n=f.sample(q)
        prior=old.query(q)[0]
        r0=site.distance(sh.Point(q+offset))
        why=''
        if not np.isfinite(grade):why='outside mesh'
        elif not re.search('Lawn|lawns|Turf|Beds|Soil|Unclassified ground|Borders|Mulch',n):why='hard surface or path'
        elif prior<max(3.55,radius+1.6):why='near prior vegetation or furnishing'
        elif r0<radius+1.6:why='building clearance'
        elif len(ids)<63 or spread<1.15 or height<4.6 or sectors<7 or np.linalg.eigvalsh(np.cov(local.T))[0]<.8:why='structure or sparse returns'
        elif abs(grade-g['ground'][i,j])>.5:why='grade mismatch'
        elif contrast<14 or leaf<.08:why='weak 2025 vegetation evidence'
        elif any(np.linalg.norm(q-t['q'])<max(4.25,t['radius']+radius) for t in keep):why='adjacent crown'
        else:
            test=q+np.array([[.52,0],[-.52,0],[0,.52],[0,-.52]])
            z,labels=f.query(test)
            if np.max(abs(z-grade))>.16 or any(re.search('Road|Walk|Curb|Brick|Concrete|missing',s) for s in labels):why='root or grade transition'
        code='LIV-T%04d-%04d'%(i,j)
        report.append(dict(id=code,zone=zone(x,y),E=x+155000,N=y+187000,returns=len(ids),sigma_m=round(spread,2),H98_AGL=round(height,3),radius_m=round(radius,2),ortho_green_fraction=round(leaf,3),contrast=round(contrast,2),old_distance=round(prior,3),footprint_clearance=round(r0,3),mesh=n,decision=why or 'inferred crown'))
        if not why:keep.append(dict(id=code,q=q,radius=round(radius,3),height=round(height,3)))
    print('peaks',Counter(r['decision'] for r in report))
    write('crowns.csv',report)
    return keep
