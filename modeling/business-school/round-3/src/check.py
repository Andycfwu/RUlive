"""Inspect delivered triangles after native glTF export. All units are metres."""
from readglb import *
from shapely.geometry import Polygon
from shapely.ops import unary_union
import hashlib
file=R/'model.glb'
doc,p=decode(file)
assert all(row['name'].startswith('RUL_RBS_') for group in ['meshes','materials'] for row in doc[group])
assert all(node['name'].startswith('RUL_RBS_') or node['name']=='RUL_RBS' for node in doc['nodes'])
assert not any(k in doc for k in ['images','textures','cameras','animations'])
assert len(doc['buffers'])==1 and 'uri' not in doc['buffers'][0]
tri=np.vstack(list(p.values()))
area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
assert np.min(area)>1e-9
def hits(t,u,v,axis=2):
    # Two-sided axis rays using projected barycentric coordinates
    i,j=[i for i in range(3) if i!=axis]
    mask=(t[:,:,i].min(1)<=u+1e-6)&(t[:,:,i].max(1)>=u-1e-6)&(t[:,:,j].min(1)<=v+1e-6)&(t[:,:,j].max(1)>=v-1e-6)
    a,b,c=t[mask].transpose(1,0,2);b=b-a;c=c-a
    d=b[:,i]*c[:,j]-b[:,j]*c[:,i]
    d[abs(d)<1e-10]=np.nan
    r=((u-a[:,i])*c[:,j]-(v-a[:,j])*c[:,i])/d
    s=((v-a[:,j])*b[:,i]-(u-a[:,i])*b[:,j])/d
    return (a[:,axis]+r*b[:,axis]+s*c[:,axis])[(r>=-1e-6)&(s>=-1e-6)&(r+s<=1+1e-6)]
top=p['Roof'][np.max(abs(p['Roof'][:,:,2]-ROOF),axis=1)<.0001]
outline=unary_union([Polygon(f[:,:2]) for f in top])
diff=outline.symmetric_difference(Polygon(bounds)).area
assert diff<.01
anchors=[]
for i,q in enumerate(bounds):
    a=top.reshape(-1,3);b=a[np.argmin(np.linalg.norm(a[:,:2]-q,axis=1))]
    anchors.append([i,*ring[i],*en(b[:2]),np.linalg.norm(b[:2]-q),b[2]])
assert max(row[5] for row in anchors)<.0001
table('anchors.csv','vertex E N actual_E actual_N delta_XY actual_H',anchors)
heights=[]
for row in rows(P/'levels.csv')[1:]:
    u,v=float(row['example_E']),float(row['example_N']);key=row['id']
    h=float(row['H_NAVD88'])
    z=max(hits(tri,*xy([u,v])))
    if key=='R02':
        # Different shoulders: compare this coordinate with the actual sample, not both shoulders' median.
        sample,=[r for r in cells if r['patch']==key and float(r['E'])==u and float(r['N'])==v]
        assert abs(z-float(sample['H_NAVD88']))<.05
    else: assert abs(z-h)<.1,(key,z,h)
    heights.append([key,u,v,h,z,z-h])
table('roof_checks.csv','patch E N patch_median_H top_hit_H difference_from_median',heights)
fits=[]
for key in roof_forms():
    surf=p['Monitor_'+key];s=samples(lambda r:r['patch']==key)
    # Top plane only, separate the vertical ribs using the four elevated monitor corners
    top=surf[np.all(surf[:,:,2]>66,axis=1)&(np.max(np.ptp(surf[:,:,:2],axis=1),axis=1)>2)]
    dz=[max(z)-h for x,y,h in s if len(z:=hits(top,x,y))]
    fits.append([key,len(s),len(dz),np.median(dz),np.percentile(np.abs(dz),90),np.min(top[:,:,2]),np.max(top[:,:,2])])
table('inclines.csv','patch source_cells hit_cells signed_median_dH p90_absolute_dH low_H high_H',fits)
x,X,y,Y=ROAD
under=tri[(tri[:,:,0].min(1)<=X)&(tri[:,:,0].max(1)>=x)&(tri[:,:,1].min(1)<=Y)&(tri[:,:,1].max(1)>=y)]
bottom=under[:,:,2].min()
assert bottom>54.80
# Full bounds rejection above is conservative and includes all triangles touching the rectangle.
# Independent forward and reverse rays continue past the portal.
ray_count=0
for start,stop in [(y,Y),(Y,y)]:
    for u in np.linspace(x,X,39):
        for h in np.r_[np.arange(36.25,54.76,.5),54.8]:
            v=hits(under,u,h,1);assert not np.any((v>=min(start,stop))&(v<=max(start,stop)))
            ray_count+=1
# Sensitivity only. Earlier broad proxy prior to the D05 registration review.
wide_conflicts=[k for k,t in p.items() if k.startswith('Incline_') and t[:,:,0].max()>=34 and t[:,:,0].min()<=53]
support=[]
for i,(a,b,c,d) in enumerate(legs,1):
    t=p[f'Incline_{i:02}']
    seat=grade(a,b)
    foot=t.reshape(-1,3);foot=foot[abs(foot[:,2]-seat+.11)<1e-4]
    center=(foot.max(0)+foot.min(0))/2
    dist=np.linalg.norm(center[:2]-[a,b])
    assert dist<.0001 and min(t[:,:,2].flat)<seat<SOFFIT<max(t[:,:,2].flat)
    z=hits(t,c,d);assert min(z)<SOFFIT<max(z)
    assert abs(min(hits(p['Underside'],c,d))-SOFFIT)<.025
    gap=max(x-t[:,:,0].max(),t[:,:,0].min()-X)
    assert gap>0
    nearest=np.linalg.norm(g[:,:2]-[a,b],axis=1)
    support.append([i,dist,center[2],seat,gap,nearest.min(),g[nearest.argmin(),2]])
table('support_checks.csv','support foot_XY_error base_H seat_H lateral_gap_whole_member nearest_ground_range nearest_ground_H',support)
# Check actual site proxy triangles as placed by the preview viewer.
ctx=json.loads((R/'.work/context.json').read_text())
ground=np.array(ctx['vertices']).reshape(-1,3)[np.concatenate(ctx['indices'][:4]).reshape(-1,3)]
for a,b,*_ in legs:assert abs(max(hits(ground,a,b))-grade(a,b))<1e-4
checks=[]
for row in rows(R/'contacts.csv'):
    u,v,h=map(float,[row['X'],row['Y'],row['H']]);point=row['point']
    lobby=row['group'].startswith('Lobby')
    mesh=p['Lobby_Entry' if lobby else 'Beck_Recess']
    groundH=max(hits(ground,u,v))
    if point=='landing':hit=None
    elif point=='sill':
        hit=min(hits(mesh,u,v),key=lambda j:abs(j-h))
        assert abs(hit-h)<1e-4
    else:
        ray=hits(mesh,u,h+.55,1) if lobby else hits(mesh,v,h+.55,0)
        assert np.any(abs(ray-(v-.09 if lobby else u+.09))<.0001)
        hit=min(hits(mesh,u,v),key=lambda j:abs(j-h))
        assert abs(hit-h)<1e-4
    checks.append([row['group'],point,h,hit,groundH,h-groundH])
table('contact_checks.csv','group point proposed_H seat_hit_H preview_H proposal_minus_preview',checks)
master=rows(R.parents[1]/'round-6/4181-ground.csv')
assert len(master)==250 and not any(r['master_H'] for r in master)
rep=dict(root='RUL_RBS',identity=True,bytes=file.stat().st_size,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
    triangles=len(tri),meshes=len(p),materials=len(doc['materials']),textures=0,primitives=sum(len(k['primitives']) for k in doc['meshes']),
    local_min=tri.min((0,1)).tolist(),local_max=tri.max((0,1)).tolist(),max_anchor_error_m=max(row[5] for row in anchors),
    roof_outline_difference_m2=diff,max_height_vs_patch_median_m=max(abs(i[-1]) for i in heights),
    conservative_underside_H=bottom,proxy_max_H=road(Y),assumed_gap_lower_bound_m=bottom-road(Y),
    road_bounds_X_X_Y_Y=ROAD,test_top_H=54.8,route_rays_each_direction=ray_count//2,route_hits=0,
    minimum_support_side_gap=min(t[4] for t in support),round5_ground_hits=0,master_samples=len(master),
    early_X34_53_overlaps=wide_conflicts,site_status='Actual road grade and clearance unresolved')
(R/'checks.json').write_text(json.dumps(rep,indent=2)+'\n');print(json.dumps(rep))
