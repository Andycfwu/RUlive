from survey import *
def footing():
    f=page('02    /    Actual post bottoms on trial terrain','Tillett Hall    •    Sections through opposite corners of each exported foot    /    Elevation in metres NAVD88',(14,7))
    for j,row in enumerate(rows('feet.csv')):
        ax=axis(f,[.062+j*.318,.25,.269,.5])
        ctr=np.array([row['E'],row['N']],float)
        tri=real(m[prefix+('TrialPosts' if j<2 else 'F024Base')])
        corners=np.array([[z['E'],z['N']] for z in rows('foot-points.csv') if z['probe']=='corner' and int(z['support'])==j+1],float)
        # Select diagonal with greatest elevation difference
        e=heights(fit,corners)[0]
        d=corners[np.abs(e-np.roll(e,2)).argmax()]-ctr;d/=np.linalg.norm(d)
        if d[0]<0:d*=-1
        sectionLine(ax,tri,ctr,d,teal,2.4)
        sectionLine(ax,fit[0],ctr,d,ink,2.4)
        h=float(row['centre_H'])
        ax.plot([0,0],[36.21,h],color=orange,lw=2,marker='o',ms=5)
        if j<2:ax.axhline(float(row['min_H'])-.02,ls='--',lw=1.3,color=blue)
        ax.set(xlim=(-.68,.68),ylim=(35.95,36.61),xlabel='Distance from centre (m)')
        ax.set_title(['N1    /    Cap near v26','N2    /    Cap near v0','N3    /    F024 pier'][j],loc='left',weight='bold',fontsize=13)
        ax.text(.04,.9,'Centre   %+.1f mm'%float(row['centre_mm']),transform=ax.transAxes,color=orange)
        ax.text(.04,.036,'Full foot   %+.1f to %+.1f mm'%(float(row['min_mm']),float(row['max_mm'])),transform=ax.transAxes)
    f.legend(handles=[Line2D([],[],color=col,ls=ls,lw=2,label=lab) for col,ls,lab in [(teal,'-','Exported post'),(ink,'-','Fit triangles'),(orange,'-','Fit minus toe'),(blue,'--','Example cut at 20 mm minimum burial')]],loc='lower center',bbox_to_anchor=(.5,.102),ncol=4,frameon=False)
    f.text(.065,.056,'Positive means buried. Negative means a gap. N3 straddles the grade break. No terrain or post changes applied.')
    f.savefig('views/Supports.png',dpi=145);plt.close(f)
def intermediate():
    band=inside&(a[:,3]==6)&(a[:,2]>37)&(a[:,2]<43)
    b=np.flatnonzero(band)
    hi=np.isin(a[b,9],a[(a[:,3]==6)&(a[:,2]>43.5)&(a[:,7]==1),9])
    save('intermediate.csv','E N H U V ordinal total same_time_class6_first_over43_5',[[*a[j,:3],*uv[j],int(a[j,7]),int(a[j,8]),int(h)] for j,h in zip(b,hi)])
    f=page('03    /    A second height band at the SE step','All 33 class 6 returns between H37 and H43 inside the GIS ring occur here. 32 share a pulse with a higher first building return.',(13,7))
    ax=axis(f,[.075,.245,.36,.52]);z=axis(f,[.54,.245,.39,.52])
    ax.set(xlim=(66,75),ylim=(-31,-22),aspect='equal',xlabel='Local U toward SE (m)',ylabel='Local V toward NE (m)')
    ax.plot(*p.T,color=ink,lw=1.7)
    ax.plot(*local(np.array(base.exterior.coords)).T,color=teal)
    ax.scatter(*uv[deep].T,color=grey,s=10)
    for flag,col in [(band&(a[:,2]<39.99),orange),(band&(a[:,2]>=39.99),blue)]:
        ax.scatter(*uv[flag].T,color=col,s=16)
        z.scatter(uv[flag,1],a[flag,2],color=col,s=24)
    z.axhline(39.91,ls=':',color=teal)
    z.set(xlabel='Local V toward NE (m)',ylabel='NAVD88 H (m)',ylim=(38.45,40.4))
    z.set_title('13 sloping points   /   20 nearly level points',loc='left',weight='bold')
    f.text(.068,.103,'Grey dots are the 49 ground conflicts. Teal marks the current base or soffit. The black line is the mapped outline.')
    f.text(.068,.063,'A sloping element and level surface are possible. The returns do not establish the material, stairs, enclosure or a pedestrian route.')
    f.savefig('views/Intermediate.png',dpi=145);plt.close(f)
def parking():
    f=page('04    /    F019 parking and loading hypotheses','Tillett Hall    •    Survey points shown within ±0.8 m of the cuts    /    Positive offset is toward the parking side',(14,8))
    d=V[20]-V[19];d/=np.linalg.norm(d)
    out=np.array([-d[1],d[0]])
    start=V[19]
    allb=real(np.concatenate(list(m.values())))
    canopy=real(np.concatenate(list(load(R/'studies/Canopy.glb')[1].values())))
    loading=real(np.concatenate(list(load(R/'studies/Loading.glb')[1].values())))
    enclosed=real(np.concatenate(list(load(R/'studies/Enclosed.glb')[1].values())))
    tab=[]
    for j,(name,pt,along,limits,study) in enumerate([('Along the strip at 5 m out',start+5*out,d,(-4,33),canopy),('Open cover   /   +16 m',start+16*d,out,(-1.3,8),canopy),('Raised platform   /   +16 m',start+16*d,out,(-1.3,8),loading),('Enclosed   /   +16 m',start+16*d,out,(-1.3,8),enclosed)]):
        ax=axis(f,[.07+.47*(j%2),.55-.365*(j//2),.398,.24])
        ax.set(xlim=limits,ylim=(34.7,41.4),ylabel='H (m)',xlabel=('Along F019' if not j else 'Outward')+' (m)')
        ax.set_title(name,loc='left',weight='bold')
        s=(xy-pt)@along;sel=(abs((xy-pt)@[-along[1],along[0]])<.8)&(s>limits[0])&(s<limits[1])
        for cat,col in [(6,blue),(2,grey)]:
            i=sel&(a[:,3]==cat);ax.scatter(s[i],a[i,2],s=6,color=col,zorder=3)
        sectionLine(ax,allb,pt,along,teal);sectionLine(ax,study,pt,along,orange,1.7)
        sectionLine(ax,fit[0],pt,along,ink,2)
    for offset in [1,3.5,5]:
        for station in np.arange(-3,30.51,.25):
            pt=start+offset*out+station*d
            h,lab=heights(fit,pt)
            tab.append([station,offset,*pt,h[0],lab[0],hit(canopy,pt),hit(loading,pt),hit(enclosed,pt)])
    save('parking.csv','station offset E N expanded_H surface canopy_top loading_top enclosure_top',tab)
    f.text(.07,.056,'Orange shows isolated studies. Blue shows building returns, grey ground, dark line expanded terrain and teal the exported wall.')
    f.savefig('views/Loading.png',dpi=145);plt.close(f)
if __name__=='__main__':
    draw();intermediate();footing();parking()
