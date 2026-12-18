"""Compare the same panes in rendered sRGB. Excludes surrounds and major bars."""
from site4176 import *
import hashlib
def pixels(path):
 a=np.array(Image.open(path).convert('RGB'),float)
 assert a.shape==(640,1024,3)
 return a@np.array([.2126,.7152,.0722])
for key,x,y in [('dining',[456,503,550,598],[(335,381),(405,422)]),('club-near',[525,561,596,633],[(380,430),(461,481)])]:
 for m in ['before','after']:
  a=pixels('previews/'+m+'-'+key+'.png')
  b=np.concatenate([a[l:r,k-7:k+7].ravel() for k in x for l,r in y])
  print(key,m,'pane luma p10,50,90',np.percentile(b,[10,50,90]).round(1),'n',len(b))
for key in ['dining','club-near','stair','doors','service','bridge-nw']:
 a=pixels('previews/before-'+key+'.png')
 b=pixels('../../round-6/follow-up/views/4176-'+key+'.jpg')
 print('Expanded R2 vs old R1 JPEG (different host and model)',key,'mean absolute luma delta',round(np.mean(abs(a-b)),3))
for key in ['sign-day','rail','bank-detail','club-detail','stair-flight','lsc-return','hall-return','bridge-nw']:
 a=[pixels(f'previews/move/{key}-{i}.png') for i in range(9)]
 delta=[np.mean(abs(u-v)) for u,v in zip(a,a[1:])]
 assert min(delta)>0
 print(key,'successive frame mean absolute deltas',np.round(delta,1))
