from pathlib import Path
from html import escape
import sys
p=Path('previews')
blocks=[]
for f in sorted(p.glob('Before-*.png')):
 g=p/f.name[7:]
 assert g.is_file()
 blocks.append(f'<h2>{g.stem}</h2><article><a href="{f.name}">Round 6 baseline<img loading="lazy" src="{f.name}"></a><a href="{g.name}">Revision<img loading="lazy" src="{g.name}"></a></article>')
assert len(blocks)>3
links=' · '.join(f'<a href="{a.name}">{a.stem}</a>' for a in sorted(p.glob('*.png')) if not (p/('Before-'+a.name)).exists() and not a.name.startswith('Before-'))
(p/'index.html').write_text(f"""<!doctype html><html lang="en"><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1"><title>{escape(sys.argv[1])}</title>
<style>body{{max-width:1540px;margin:4vw auto;background:#f4f2ed;color:#163042;font:17px system-ui;padding:0 3vw}}h1{{font-size:2.5em;letter-spacing:-.04em}}article{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}img{{width:100%;display:block;margin:8px 0}}a{{color:#056459}}h2{{margin:2em 0 .4em}}@media(max-width:760px){{article{{display:block}}}}</style>
<b>LIVINGSTON &nbsp; / &nbsp; 17 DEC 2026</b><h1>{escape(sys.argv[1])}</h1><p>{len(blocks)} matched Chromium views · expanded ground · other building roots hidden for inspection · select a view for full resolution</p>
<p>Offline drawings &nbsp; {links}</p>{''.join(blocks)}</html>""")
print('Matching pairs',len(blocks))
