set -e
mkdir -p tmp/pdfs output/pdf build
P=~/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/bin/python
$P tools/guide.py
pdftoppm -scale-to 810 -png output/pdf/Livingston-Field-Guide.pdf tmp/pdfs/page
$P - <<'PY'
from PIL import Image
from pathlib import Path
from pypdf import PdfReader
a=sorted(Path('tmp/pdfs').glob('page-*.png'));r=PdfReader('output/pdf/Livingston-Field-Guide.pdf')
print('pages',len(r.pages),'fields',len(r.get_fields()))
for i in range(0,len(a),4):
 out=Image.new('RGB',(4*380,680),'white')
 for j,p in enumerate(a[i:i+4]):
  im=Image.open(p);im.thumbnail((378,675));out.paste(im,(j*380,0))
 out.save('tmp/pdfs/s%d.jpg'%i,quality=90)
PY
$P - <<'PY'
from pypdf import PdfReader
r=PdfReader("output/pdf/Livingston-Field-Guide.pdf")
fields=r.get_fields()
ann=[item.get_object() for p in r.pages for item in p.get('/Annots',[])]
widgets=[i for i in ann if i['/Subtype']=='/Widget']
links=[i for i in ann if i['/Subtype']=='/Link']
assert len(fields)==len(widgets)==55 and len(r.pages)==13 and len(links)>=24
assert all(f['/FT']=='/Btn' and f['/V']=='/Off' for f in fields.values())
assert all(i['/AS']=='/Off' and {'/Off','/Yes'}<=set(i['/AP']['/N']) for i in widgets)
print(len(links),'links and',len(widgets),'checkboxes checked')
PY
