from survey import *
def footing():
    f=page('02    /    Retained supports on consolidated Round 6','Tillett Hall    •    Sections through opposite corners of each exported foot    /    Elevation in metres NAVD88',(14,7))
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
        ax.text(.04,.9,'Centre   %+.1f mm'%float(row['toe_minus_site_mm']),transform=ax.transAxes,color=orange)
        ax.text(.04,.036,'Full foot   %+.1f to %+.1f mm'%(float(row['least_mm']),float(row['greatest_mm'])),transform=ax.transAxes)
    f.legend(handles=[Line2D([],[],color=col,ls=ls,lw=2,label=lab) for col,ls,lab in [(teal,'-','Exported post'),(ink,'-','Fit triangles'),(orange,'-','Toe minus ground'),(blue,'--','Example cut at 20 mm minimum burial')]],loc='lower center',bbox_to_anchor=(.5,.102),ncol=4,frameon=False)
    f.text(.065,.056,'Negative means buried. Positive means a gap. N3 straddles the grade break. No terrain or post changes applied.')
    f.savefig('previews/Supports.png',dpi=145);plt.close(f)

if __name__=='__main__':
    draw();footing()
    f=page('4146    /    Ground wall and overhead projection','Grid north up    •    Proposed wall in green, earlier wall dashed. Blue dots show the 49 ground returns.',(10,9))
    ax=axis(f,[.08,.14,.84,.71]);ax.set(aspect='equal',xlabel='Easting − 155385 m',ylabel='Northing − 187395 m')
    ref=np.array([155385,187395])
    ax.fill(*(V-ref).T,color='#e5ebe8')
    for shape,col,style,lab in [(ring,ink,'-','Mapped roof'),(base,orange,'--','Round 3'),(current,teal,'-','Round 4')]:
        ax.plot(*(np.array(shape.exterior.coords)-ref).T,color=col,ls=style,lw=1.6,label=lab)
    ax.scatter(*(xy[deep]-ref).T,s=8,color=blue)
    for k in ['Signed','Plaque53','Metal','WalkDoor','WalkPosts']:
        for r in rows('new-contacts.csv'):
            if r['mesh']==k:
                pt=np.array([r['E'],r['N']],float)-ref
                ax.scatter(*pt,marker='s',color=orange if k!='WalkPosts' else ink,s=18)
    for k in [0,1,5,8,9,10,11,12,19,23,24,25,26]:
        ax.annotate('v%d'%k,V[k]-ref,xytext=(4,3),textcoords='offset points',fontsize=9)
    for loc,tag in [((14,84),'Carr   /   53'),((63,72),'A   /   colonnade'),((83,60),'B   /   signed return'),((99,33),'C   /   small circle'),((11,13),'F019   /   hold')]:
        ax.text(*loc,tag,fontsize=10,weight='bold')
    ax.legend(loc='lower left',frameon=False)
    f.text(.08,.037,'Orange squares mark threshold tests. Dark squares show new post centres. Walks and fixtures remain site work.')
    f.savefig('previews/Plan.png',dpi=150)
    f=page('4146    /    Door and pier sections','Two parallel NW cuts and a transverse cut across the threshold bays. Markers show returns within 0.60 m.',(14,7))
    main=real(np.concatenate(list(m.values())))
    shallowMesh=real(np.concatenate(list(load('studies/Recess.glb')[1].values())))
    for j,(pt,d,xrange,title) in enumerate([(en([67.12,-24.82]),u,(-1,9),'Signed pair to open edge'),(en([67.12,-26.78]),u,(-1,9),'Second pair to open edge'),(en([67.23,-25.5]),v,(-5,6),'Across door leaves')]):
        ax=axis(f,[.05+j*.322,.25,.275,.5]);ax.set(xlim=xrange,ylim=(35.8,40.35),xlabel='Station (m)')
        ax.set_title(title,loc='left',weight='bold')
        if j!=2:sectionLine(ax,shallowMesh,pt,d,orange,1.4,'dashed')
        sectionLine(ax,main,pt,d,teal)
        sectionLine(ax,fit[0],pt,d,ink)
        mask=deep&(abs((xy-pt)@[-d[1],d[0]])<.6)
        ax.scatter((xy[mask]-pt)@d,a[mask,2],s=18,color=orange,zorder=5)
    f.text(.055,.118,'Green = exported geometry. Dark = expanded host. Dashed = shallower alternative. Orange dots = nearby class 2 points.')
    f.text(.055,.061,'Trial depth from v10 plane to backing wall 6.69 m. The 49 returns test clearance only. The back wall remains closed.')
    f.savefig('previews/Doors.png',dpi=145)
