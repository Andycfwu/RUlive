"""Time full build and independent upgrade in fresh processes."""
from support import *
import subprocess
def snapshot():
 return {str(p.relative_to(OUT)):(sha(p.read_bytes()),p.stat().st_mtime_ns,p.stat().st_ino) for p in OUT.rglob('*') if p.is_file()}
def run(*args):
 start=time.perf_counter()
 r=subprocess.run([sys.executable,'-B',str(W/'generate.py'),*args],cwd=W.parents[3],check=True,capture_output=True,text=True)
 print(r.stdout,flush=True)
 return dict(seconds=time.perf_counter()-start,log=r.stdout)
if __name__=='__main__':
 a=run();before=snapshot()
 b=run('--id','4160');after=snapshot()
 assert before.keys()==after.keys()
 changed=[k for k,v in before.items() if after[k][0]!=v[0]]
 written=[k for k,v in before.items() if after[k]!=v and k.endswith('.glb')]
 report=dict(full=a,isolated=b,files=len(before),different_hashes=changed,changed_glb_inodes_or_times=written,assets=before['assets.json'][0])
 print(changed,written);dump(W/'proof/rebuild.json',report)
 assert not changed and all(k.startswith('buildings/4160-') for k in written)
