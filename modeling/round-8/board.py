"""Round 8 coordination. Each ticket has a separate owner and sealed handoff."""
from pathlib import Path
from collections import Counter
import argparse, csv, hashlib, json, re, statistics, struct

from workspace import HERE, ROOT, PLAN, CHECKOUT, check_tree, tree
WORK=None  # isolated test directory
PIN=HERE/'baseline.json'
TASKS=PLAN['tasks']
FIELDS=['id','subject','zone','owner','confidence','evidence','finding','next_check']
def need(ok, reason):
    if not ok: raise ValueError(reason)
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def read(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))
def baseline():
    return json.loads(PIN.read_text())
def write_once(path,obj):
    with path.open('x') as f: json.dump(obj,f,indent=2,ensure_ascii=False); f.write('\n')
def release(name):
    matches=[r for r in json.loads((ROOT/'campus-map/releases.json').read_text()) if r['id']==name]
    need(len(matches)==1, 'Missing or duplicate release '+name)
    r=matches[0]
    return ROOT/r['directory']/'assets/Livingston.glb',ROOT/r['bridge']/'assets/Bridge-study.glb'
def root_check(path,buildings):
    with path.open('rb') as f:
        magic,v,size,n,kind=struct.unpack('<4sIII4s',f.read(20))
        need((magic,v,size,kind)==(b'glTF',2,path.stat().st_size,b'JSON'),'Invalid GLB header')
        doc=json.loads(f.read(n))
    roots=[doc['nodes'][i] for i in doc['scenes'][doc.get('scene',0)]['nodes']]
    names=[x.get('name','') for x in roots]
    need(all(names) and len(names)==len(set(names)),'Duplicate or unnamed root')
    need(set(x for x in names if x.startswith('RUL_'))==set(buildings),'Wrong building set or study in campus')
    for r in roots:
        if r['name'] in buildings:
            for k,identity in [('matrix',[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]),('scale',[1]*3),('translation',[0]*3),('rotation',[0,0,0,1])]:
                need(r.get(k,identity)==identity,'Nonidentity '+r['name'])
    ids=[doc['nodes'][j].get('extras',{}).get('outdoorId') for r in roots
         if r.get('extras',{}).get('outdoorTile') for j in r.get('children',[])]
    need(all(ids) and len(ids)==len(set(ids)), 'Duplicate or missing outdoor ID')
    return len(names),set(ids)
def snapshot():
    name=PLAN['release']
    campus,bridge=release(name)
    aset=campus.parent
    assembly=json.loads((aset/'assembly.json').read_text())
    models=json.loads((ROOT/PLAN['buildingSource']).read_text())['models']
    files={k:'modeling/'+PLAN['sourceOverrides'].get(k,spec[1])+'/model.glb' for k,spec in models.items()}
    bkeys=[r for group in PLAN['owners'].values() if isinstance(group,list) for r in group]
    need(sorted(bkeys)==sorted(files),'Each model must have a unique owner')
    n,ids=root_check(campus,set(files)-{'RUL_BRIDGE'})
    inv=read(aset/'inventory.csv')
    need(len({i['id'] for i in inv})==len(inv),'Duplicate inventory ID')
    need(ids=={i['id'] for i in inv if i['status']=='reconstructed'},'Export differs from added inventory')
    shots=json.loads((aset/'after.json').read_text())['shots']
    protected=[*aset.glob('*.*'),bridge,*[ROOT/k for k in files.values()],ROOT/PLAN['buildingSource'],
               ROOT/'campus-map/build/app.js',ROOT/'campus-map/public/places.json',ROOT/'campus-map/outdoors.js',
               ROOT/'campus-map/app.js',ROOT/'campus-map/tools/audit.py',ROOT/'master-round-7-plaza/tools/surface_read.py',
               ROOT/'modeling/round-7/evidence.csv',*sorted((aset.parent/'tools').glob('*.*'))]
    hashes={str(p.relative_to(ROOT)):sha(p) for p in sorted(set(protected)) if p.is_file()}
    need(hashes[str(campus.relative_to(ROOT))]==assembly['sha256'],'Current export does not match its assembly')
    return dict(release=name,campus_glb=str(campus.relative_to(ROOT)),bridge_glb=str(bridge.relative_to(ROOT)),
        sha256=assembly['sha256'],building_sources=files,roots=n,added=len(ids),
        inventory=dict(Counter(i['presence'] for i in inv)),zone_status=dict(Counter(i['status'] for i in read(aset/'zones.csv'))),
        category_status=dict(Counter(i['status'] for i in read(aset/'coverage.csv'))),
        ground_by_zone=dict(Counter(i['zone'] for i in read(aset/'priority-ground.csv'))),
        control_flags=dict(Counter(i['group'] for i in read(aset/'grade-review.csv'))),
        ground_samples=sum(int(i['ground_samples']) for i in read(aset/'zones.csv')),
        supports=len(read(aset/'readback.csv')),field_origins=len(read(aset/'cameras.csv')),
        bytes=campus.stat().st_size,triangles=assembly['triangles'],shots=len(shots),
        medians={k:statistics.median(r[k] for r in shots) for k in ('calls','triangles')},protected=hashes)
def verify():
    b=baseline()
    need(b['release']==PLAN['release'] and release(b['release'])==(ROOT/b['campus_glb'],ROOT/b['bridge_glb']),'Baseline registry changed')
    changed=[p for p,h in b['protected'].items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
    need(not changed,'Protected files changed. Notify master and preserve all changes. '+str(changed))
    return b

def ticket(k):
    # A later, unrelated assignment can be added without invalidating active tickets.
    common={key:value for key,value in PLAN.items() if key!='tasks'}
    contract=hashlib.sha256(json.dumps(common,sort_keys=True).encode()).hexdigest()
    return dict(task=k,**TASKS[k],contract=contract,pin=sha(PIN),baseline_sha256=baseline()['sha256'])
def packet(k):
    return (WORK or (tree(TASKS[k]['owner'])/'modeling/round-8/work'))/k

def guard(k):
    if WORK is not None: return
    check_tree(TASKS[k]['owner'])
    shared=ROOT/'modeling/round-8'
    for name in ['board.py','workspace.py','ground.py','baseline.json','plan.json']:
        need(sha(HERE/name)==sha(shared/name),'Coordination files differ from main. Ask master to reconcile '+name)
    for path in [packet(k).parent,HERE,HERE.parent]:
        need(not path.is_symlink(),'Linked packet path')

def claim(k):
    guard(k)
    d=packet(k)
    need(not d.parent.is_symlink(),'Work directory must be local')
    d.mkdir(parents=True,exist_ok=False)
    write_once(d/'ticket.json',ticket(k))
    (d/'STATUS.md').write_text('Working · '+TASKS[k]['scope']+'\n')
    with (d/'findings.csv').open('x',newline='') as f:csv.writer(f).writerow(FIELDS)
    print('Reserved',d)
def inspect(k):
    d=packet(k)
    need(not d.is_symlink() and not d.parent.is_symlink(),'No linked packets')
    need(json.loads((d/'ticket.json').read_text())==ticket(k),'Stale base or assignment '+k)
    need((d/'STATUS.md').read_text().strip(),'Status missing')
    for name in TASKS[k].get('required',[]):
        p=d/name
        need(p.is_file() and p.stat().st_size>0,'Missing handoff file '+name)
    for p in d.rglob('*'):
        if str(p.relative_to(d))==TASKS[k].get('study'):
            need(p.is_file() and not p.is_symlink() and 20<p.stat().st_size<=8*1024*1024,'Invalid study size or link')
            with p.open('rb') as f:
                need(f.read(12)==struct.pack('<4sII',b'glTF',2,p.stat().st_size),'Invalid study header')
            continue
        need(not p.is_symlink() and p.suffix.lower() not in {'.glb','.gltf','.blend','.laz','.heic'},'Evidence only, no model copies or links '+str(p))
    rows=read(d/'findings.csv')
    need(rows and list(rows[0])==FIELDS,'Empty or malformed findings '+k)
    seen=set()
    for r in rows:
        need(None not in r and all(v and v.strip() for v in r.values()),'Missing field in '+str(r))
        need(re.fullmatch(k+'-[0-9]{3}',r['id']) and r['id'] not in seen,'Duplicate or wrong issue ID '+r['id'])
        seen.add(r['id'])
        need(r['zone'] in TASKS[k]['zone'].split(','),'Wrong zone '+r['zone'])
        need(r['owner'] in PLAN['owners'] and r['confidence'] in ('verified','inferred','unknown'),'Bad owner or confidence')
    if k in ('B1-02','B2-02'):
        flags=read(d/'flags.csv')
        expected={(r['E'],r['N']) for r in read(ROOT/'master-round-8/assets/priority-ground.csv') if r['zone'] in TASKS[k]['zone'].split(',')}
        need(len(flags)==len(expected) and {(r['E'],r['N']) for r in flags}==expected,'Use one row per ground flag with original E and N strings')
    if k=='G01':
        pts=read(ROOT/'master-round-8/assets/priority-ground.csv')
        expected={r['E']+','+r['N'] for r in pts if r['zone']=='01'}
        need(expected.issubset(r['subject'] for r in rows),'Use exact E,N as one quoted subject per priority point in 01')
    need((d/'HANDOFF.md').read_text().strip(),'Handoff missing')
    return {str(p.relative_to(d)):sha(p) for p in sorted(d.rglob('*'))
            if p.is_file() and p!=d/'receipt.json' and p.name!='.DS_Store'}
def submit(k):
    guard(k)
    files=inspect(k)
    write_once(packet(k)/'receipt.json',dict(task=k,files=files))
    print(k,'ready for master review. Freeze this folder.')
def status():
    if WORK is None and CHECKOUT==ROOT:
        check_tree('master')
        for owner in PLAN['worktrees']:
            dest=tree(owner)
            check_tree(owner,dest)
            folder=dest/'modeling/round-8/work'
            need(not folder.is_symlink(),'Linked work directory')
            if folder.exists():
                for p in folder.iterdir():
                    if p.name.startswith('.'):continue
                    need(p.name in TASKS and p==packet(p.name) and p.is_dir() and not p.is_symlink(),'Unexpected packet '+str(p))
    for k,t in TASKS.items():
        d=packet(k)
        state='unclaimed'
        if d.exists():
            need(json.loads((d/'ticket.json').read_text())==ticket(k),'Stale packet '+k)
            state=(d/'STATUS.md').read_text().splitlines()[0][:100]
            if (d/'receipt.json').exists():
                need(json.loads((d/'receipt.json').read_text())==dict(task=k,files=inspect(k)),'Changed after submission '+k)
                state='ready for review'
        print(k,t['owner'],state)
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('command',choices=['pin','check','claim','submit'])
    cli.add_argument('task',nargs='?',choices=TASKS)
    a=cli.parse_args()
    try:
        if a.command=='pin':
            check_tree('master')
            write_once(PIN,snapshot())
        b=verify()
        print(b['release'],b['sha256'],'· protected files match')
        if a.command in ('claim','submit'):
            need(a.task,'Specify task ID')
            (claim if a.command=='claim' else submit)(a.task)
        elif a.command=='check' and a.task:
            guard(a.task)
            print(a.task,'worktree and branch match')
        else:status()
    except (OSError,ValueError,KeyError,IndexError) as err:
        raise SystemExit('STOP · '+str(err))
