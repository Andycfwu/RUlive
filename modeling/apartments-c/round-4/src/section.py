"""Sections through exported meshes. On new contacts sample the actual bottom faces."""
from hostfit import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
model=list(triangles('model.glb'))
with open('extra.csv','w',newline='') as out:
    w=csv.writer(out)
    w.writerow(['element','samples','foot_H','center_grade_H','center_mm','min_mm','max_mm','missing'])
    def report(key,pts,h):
        g=surface(pts)
        assert np.isfinite(g).all()
        gap=(h-g)*1000
        w.writerow([key,len(g),round(h,4),round(g[0],5),round(gap[0],2),round(gap.min(),2),round(gap.max(),2),np.isnan(g).sum()])
    for n,m,t in model:
        if n in ('RUL_C_Parking','RUL_C_Courtyard') and m=='RUL_C_Satin':
            bottom=t[(abs(t[:,:,2]-t[:,:,2].min())<1e-5).all(1)]
            assert len(bottom)==2
            q=np.unique(bottom.reshape(-1,3),axis=0)
            assert len(q)==4
            # Rectangular rail is 2.09 x .172 or .091, translated and rotated with each wall.
            a,b,c,e=q[:,:2]
            pts=np.array([a+i*(c-a)+j*(b-a) for i in np.linspace(0,1,105) for j in np.linspace(0,1,11)])
            assert np.linalg.norm(a+(c-a)+(b-a)-e)<.0001
            report(n[6:],np.vstack([q[:,:2].mean(0),q[:,:2],pts]),q[:,2].mean())
        if n=='RUL_C_Bike' and m=='RUL_C_Stone':
            for i,col in enumerate(np.split(t,5)):
                v=col.reshape(-1,3)
                q=np.unique(v[v[:,2]<38],axis=0)
                assert len(q)==12
                report('Court column '+str(i+1),np.vstack([q[:,:2].mean(0),q[:,:2]]),q[:,2].min())
fig,axes=plt.subplots(2,1,figsize=(12,8.8),layout='constrained')
ink='#1d3744'
fig.suptitle('4179    /    Passage sections through the export',color=ink,fontsize=20,weight='bold')
for ax,(k,val,lo,hi,top,title,captions) in zip(axes,[
 (0,155.78,-7,14,47,'01   Joyce Kilmer to courtyard     /     U 155.78 m', [(-5.2,45.35,'High soffit  44.81'),(1.5,42.22,'Crosspiece  41.54'),(10.35,45.6,'Grille*')]),
 (1,33.37,84,100,44,'02   Garden to courtyard     /     V 33.37 m',[(87,41.2,'Garden soffit  40.53')])]):
    d=1-k
    for label,path,color,weight in [('prior','../round-3/model.glb','#dd875c',2.2),('new','model.glb',ink,1.2)]:
        lines=[]
        for n,m,t in (model if label=='new' else triangles(path)):
            a=t[(t[:,:,k].min(1)<val)&(t[:,:,k].max(1)>=val)]
            b=np.roll(a,1,axis=1)
            mask=(a[:,:,k]<val)!=(b[:,:,k]<val)
            a,b=a[mask],b[mask]
            cut=a+(b-a)*((val-a[:,k])/(b[:,k]-a[:,k]))[:,None]
            lines.extend(cut[:,[d,2]].reshape(-1,2,2))
        ax.add_collection(LineCollection(lines,colors=color,linewidths=weight))
    xs=np.linspace(lo,hi,420)
    heights=surface(np.c_[xs,xs*0+val][:,::1 if k else -1])
    ax.fill_between(xs,35,heights,color='#b5ded0')
    ax.plot(xs,heights,color='#067666',lw=1.8)
    for x,y,t in captions:ax.text(x,y,t,color=ink,fontsize=10,bbox=dict(fc='white',alpha=.92,ec='none',pad=2))
    ax.set(xlim=(lo,hi),ylim=(36,top),ylabel='NAVD88 H  /  m',xlabel=('V' if k==0 else 'U')+'   /   m')
    ax.set_title(title,loc='left',weight='bold',color=ink)
    ax.spines[['right','top']].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(color='#e4eaec',lw=.6)
    ax.legend(handles=[Line2D([0],[0],color=c,lw=2,label=l) for l,c in [('Round 3','#dd875c'),('Round 4',ink),('Host','#067666')]],loc='center',bbox_to_anchor=(.5,.26),ncol=3,frameon=False)
axes[0].text(.03,.42,'* Grille location and soffit step estimated',transform=axes[0].transAxes,color='#866034')
fig.savefig('previews/Section.png',dpi=145)

# Profile the two distinct host walk edges, away from shared triangle boundaries.
with open('host-edges.csv','w',newline='') as out:
    w=csv.writer(out)
    w.writerow(['cut','cross_station','inside_H','outside_H','out_minus_in_mm','exact_edge_H'])
    for name,k,value,sign,start,end in [('street court exit',1,9.95,1,152,159.5),('garden court exit',0,98.08,1,30,36.8)]:
        a=np.arange(start,end+.001,.05)
        p=np.c_[a,np.full_like(a,value)][:,::1 if k else -1]
        off=np.array([1-k,k])*.01*sign
        x,y,z=map(surface,[p-off,p+off,p])
        for u,i,j,h in zip(a,x,y,z):
            w.writerow([name,round(u,3),round(i,5),round(j,5),round((j-i)*1000,2),round(h,5)])
        print(name,'delta mm',np.nanmin(y-x)*1000,np.nanmax(y-x)*1000,'missing in/out/exact',*[np.isnan(g).sum() for g in (x,y,z)])
