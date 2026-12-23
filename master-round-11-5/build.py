"""Assemble a private comparison without modifying any producer output."""
import json,hashlib,subprocess,shutil,os
from pathlib import Path
here=Path(__file__).resolve().parent
os.chdir(here)
M=here.parent
D=M/'master-round-10-5/RUN'
B=M/'master-busch-blender'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,data):
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,separators=(',',':')))
    tmp.replace(p)
out=here/'out'
out.mkdir(exist_ok=True)
(here/'proof').mkdir(exist_ok=True)
(here/'cache').mkdir(exist_ok=True)
if not (out/'assets').exists():
    subprocess.run(['cp','-cR',B/'out/assets',out],check=True)
shutil.copyfile(B/'out/search.json',out/'search.json')
owners={a['id']:Path(a['packet']) for a in read(M/'modeling/round-11/assignments.json')}
trial=owners['QA']/'runs/pins-aghxwpt5/trial/out/manifest.json'
assert sha(trial)=='6d972094d009f4d8737ec38244752df5cdccd595e5603cd3109fa24a928f5473'
assert sha(B/'out/manifest.json')=='24dbbe1bd23883c55290eba9be10556808685a6b93266a6f42638de99053e0b1'
assert sha(D/'out/manifest.json')=='397409fbf6e58425228d6c854c6879e46caa8d7f7094a2312ef44508b2c8695e'
# The archived RUN receipts predate the 10.5 repairs. Keep original and corrected hashes together.
receipts=[]
for line in (D/'SHA256SUMS').read_text().splitlines():
    old,k=line.split(None,1)
    receipts.append(dict(file=k,upstream=old,prepared=sha(D/k)))
save(here/'proof/run-reconciliation.json',receipts)
(here/'proof/10.5.sha256').write_text(''.join(f"{a['prepared']}  {a['file']}\n" for a in receipts))
r=read(B/'out/runtime.json')
m=read(trial)
rows={(a['id'],a['lod']):a for a in m['assets']}
assert len(rows)==len(m['assets'])==2893
for a in read(B/'out/manifest.json')['assets']:assert rows[a['id'],a['lod']]==a
pins={};models=[];shots={}
for name,folder in owners.items():
    index=folder/'out/index.json'
    pins[str(index)]=sha(index)
    if name=='QA':continue
    for lst in sorted(folder.glob('out/*/assets.json')):
        p=lst.parent;i=p.name
        for f in p.glob('*.json'):pins[str(f)]=sha(f)
        for f in p.glob('*.blend'):pins[str(f)]=sha(f)
        for a in read(lst):
            f=p/a['path'];h=sha(f)
            assert h==a['sha256'] and h in index.read_text() and f.stat().st_size==a['bytes']
            pins[str(f)]=h
            row=rows[a['id'],2]
            if name=='LSC':
                assert row['sha256']=='ddbaf58095cd2b0017ba47723751418b4d251a0a653745fb1ac0f73d0e9bde1e'
                assert row['bounds']==a['bounds']
                row={**a,'path':'assets/'+h+'.glb'}
                m['comparison'].append(row)
            elif name=='DSC':
                assert row['sha256'].startswith('9f1cd16b') and h.startswith('875ca04b')
                row.update(a,path='assets/'+h+'.glb')
            else:assert row['sha256']==h
            if name=='KIT':
                for dep,digest in read(p/'patch.json')['testedGEO'].items():
                    if dep.endswith('/8320.glb'):assert sha(dep).startswith('875ca04b')
                    else:assert sha(dep)==digest
            if name in ['CASC','CSC','DSC']:
                row['qa']={'range':78,'exit':99}
            if name in ['KIT','GEO']:
                for k,digest in row['qa']['requires'].items():
                    assert rows[k,2 if k.startswith('site:r11:') else 1]['sha256']==digest
                if name=='GEO':
                    patch=read(p/'patch.json')
                    for cut in row['qa']['cuts']:
                        assert any(a['id']==cut['id'] and a['removeTriangleRuns']==cut['runs'] for a in patch['replaced'])
            dest=out/row['path']
            if not dest.exists():shutil.copyfile(f,dest)
            models.append(str(dest))
        if name not in ('KIT','GEO'):
            views=read(p/'views.json')
            if i=='4160':
                for view in views:
                    view[0]=view[0].replace('-',' ').title()
                    r['places'][i]['views'].append(view)
                continue
            for k in [3,5]:
                v=read(owners['KIT']/('out/'+i+'/views.json'))[k]
                views.append(v)
            if i=='8320':
                views.append(['South steps · lower landing',[114.0,-6.40,4532.45],[108.0,-5.4,4535.0],65])
                views.append(['South steps · upper landing',[106.6,-4.26,4536.2],[112.9,-6.91,4532.7],66])
            r['places'][i]=dict(title=read(lst)[0]['campus'],views=views)
for a in m['assets']+m['comparison']:
    f=out/a['path']
    assert f.stat().st_size==a['bytes'] and sha(f)==a['sha256'],f
    if a.get('qa') and a['kind']=='site':
        for c in rows['building:'+a['id'].split(':')[2],2]['cells']:
            if a['id'] not in m['spatial'][c]:m['spatial'][c].append(a['id'])
assert len(models)==13
walk=rows['site:621_750:r8-walk',2]
assert walk['sha256']=='c6b97ecc163b4c36082cbe3e0174253a8f12a8201da18b631239becd3556c618'
h=subprocess.check_output(['node','pack.cjs',walk['sha256']],text=True).strip()
f=out/'assets'/(h+'.glb')
assert sha(f)==h
m['comparison'].append(dict(walk,sha256=h,bytes=f.stat().st_size,path='assets/'+h+'.glb'))
models.append(str(f))
save(here/'proof/inputs.json',pins)
save(out/'runtime.json',r)
subprocess.run(['node','src/bundle.cjs'],check=True)
for k in m['files']:
    if k in ['index.html','style.css','view.js','catalog.js']:shutil.copyfile(here/'cache'/k,out/k)
    elif k=='provenance.json':save(out/k,dict(base=sha(trial),inputs=pins,scope='Local student center comparison'))
    elif k=='coverage.json':save(out/k,dict(assets=len(rows),centers=list(r['centers']),pending='Field, mobile and routing review'))
    m['files'][k]=sha(out/k)
m['version']='r11.5-'+m['files']['view.js'][:10]
m['reviewBase']=sha(trial)
save(out/'manifest.json',m)
print('served hash',sha(out/'manifest.json'),flush=True)
if not os.getenv('FAST'):
    val=json.loads(subprocess.check_output(['node',owners['QA']/'src/validate.cjs',*models]))
    assert all(not v['errors'] and not v['warnings'] for v in val.values())
    save(here/'proof/validation.json',val)
    subprocess.run(['node','compress.cjs'],check=True)
