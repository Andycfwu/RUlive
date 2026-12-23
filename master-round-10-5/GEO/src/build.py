"""Packet-local terrain batches. Unselected published cells remain available for combined checks."""
from core import *
import subprocess,sys,time,argparse,shutil
def run():
    pa=argparse.ArgumentParser(description=__doc__)
    pa.add_argument('areas',nargs='*',help='all, pilots, campus keys or individual REG keys')
    mode=pa.add_mutually_exclusive_group()
    mode.add_argument('--verify',action='store_true',help='repeat exchange tests, sampling and dependency checks')
    mode.add_argument('--refresh',action='store_true',help='refresh dependencies, maps and provenance only')
    pa.add_argument('--sources',action='store_true',help='reprocess classified survey and R8 from local originals for all areas')
    a=pa.parse_args()
    if a.sources and (a.refresh or a.verify or a.areas):pa.error('--sources must rebuild all')
    if any(not pick([k]) for k in a.areas):pa.error('unknown or excluded cell/campus')
    assert Path.cwd()==B.parents[3] and B.name=='GEO'
    if shutil.disk_usage(B).free<1_500_000_000:raise RuntimeError('check storage before batch')
    (B/'checks').mkdir(exist_ok=True)
    C.mkdir(exist_ok=True)
    st=time.monotonic();timings={}
    def call(name,*args):
        cmd=['node'] if name.endswith('cjs') else [sys.executable,'-B']
        t=time.monotonic()
        print('Running',name,*args,flush=True)
        subprocess.run([*cmd,str(B/'src'/name),*args],check=True)
        timings[name]=round(time.monotonic()-t,3)
    if not a.refresh and not a.verify:
        if a.sources or not (C/'observations.json').is_file():call('observe.py')
        if a.sources or not (O/'r8-floors.npz').is_file():call('protect.py')
        call('dem.py',*a.areas)
        call('grid.py',*a.areas)
        call('heights.py')
        call('mesh.py',*a.areas)
    if not a.refresh:
        for task in ['seams.py','validate.cjs','test_surface.py','contacts.py','levels.py','anchors.py','review.py','check_exchange.py']:call(task)
    for task in ['peers.py','maps.py','report.py']:call(task)
    manifest=''.join(f'{sha(p)}  {p.relative_to(B)}\n' for directory in (O,B/'src') for p in sorted(directory.rglob('*')) if p.is_file())
    put(B/'checks/out.sha256',manifest.encode())
    result=dict(args=sys.argv[1:],seconds=round(time.monotonic()-st,3),steps=timings,
        bytes={d.name:sum(p.stat().st_size for p in d.rglob('*') if p.is_file()) for d in (O,C,B/'src')})
    mode='refresh' if a.refresh else 'verify' if a.verify else '-'.join(a.areas) or 'all'
    save(B/'checks'/('time-'+mode+'.json'),result)
    print(result)
if __name__=='__main__':run()
