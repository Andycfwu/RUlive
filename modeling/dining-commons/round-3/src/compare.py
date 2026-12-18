"""Label matched native browser captures for a quick review, retaining raw PNGs alongside."""
from PIL import Image,ImageDraw,ImageFont
w=684;h=428
im=Image.new('RGB',(2*w+86,4*(h+74)+120),'#f9f8f4')
d=ImageDraw.Draw(im)
def title(x,y,t,size,accent=False):
 f=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',size)
 d.text((x,y),t,font=f,fill='#9f1f32' if accent else '#193943')
title(30,25,'Livingston Dining Commons    /    4176',38)
title(31,83,'ROUND 2     /     Historic transom',21)
title(w+56,83,'ROUND 3     /     Current fascia',21,True)
for i,(key,name) in enumerate([('sign-day','Daylight     /     Dining from the court'),('angle-evening','Evening lighting test     /     Stair side'),('arcade','4176 stair end     /     Provisional return depth'),('rail','4176 bridge end     /     Separate arcade and rail')]):
 y=128+i*(h+74)
 for j,mode in enumerate(['before','after']):
  a=Image.open('previews/'+mode+'-'+key+'.png')
  im.paste(a.resize((w,h),Image.Resampling.LANCZOS),(30+j*(w+26),y))
 title(31,y+h+16,name,22)
im.save('previews/comparison.jpg',quality=94)
