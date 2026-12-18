from field import *
f,ax=plt.subplots(figsize=(8,7))
overview(ax)
ax.axis('off')
for number,loc,end in [('A',(79,85),(53,67)),('B',(112,76),(81,55)),('C',(117,23),(94,34)),('D',(7,8),(52,18)),('E',(7,100),(24,83))]:
 ax.annotate(number,xy=end,xytext=loc,weight='bold',ha='center',va='center',color='white',bbox=dict(boxstyle='circle,pad=.45',facecolor=orange,edgecolor='white'),arrowprops=dict(arrowstyle='-|>',color=orange,lw=2))
for i in [0,1,5,8,10,12,19,23,25]:
 pt=verts[i]
 ax.text(*pt,'v'+str(i),ha='center',va='center',color=ink,fontsize=8,bbox=dict(facecolor='white',edgecolor='none',pad=.2))
ax.text(45,46,'TILLETT',color='white',ha='center',fontsize=14)
for loc,lab in [((10,116),'Carr'),((83,118),'Towers'),((128,65),'Lucy Stone'),((19,-10),'Parking'),((95,8),'Small circle')]:ax.text(*loc,lab,ha='center',color=ink)
ax.annotate('N',xy=(-12,116),xytext=(-12,102),arrowprops=dict(arrowstyle='-|>'))
ax.set_title('Tillett Hall   /   sides visible from the walks',color=ink)
f.tight_layout()
f.savefig('previews/Sides.png',bbox_inches='tight',dpi=105)
