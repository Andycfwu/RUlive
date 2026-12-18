"""Fetch the adjacent extent from the same public services used by phase 1A."""
import json,subprocess
from pathlib import Path
for layer in ['ruwalk','rurd','rupark']:
    out=Path('sources')/(layer+'.json')
    if out.exists(): continue
    url=Path('../phase-1a/cache/'+layer+'.url').read_text().strip().replace('187700','187560').replace('187972','187715')
    data=json.loads(subprocess.check_output(['curl','--max-time','35','--retry','2','-fsSL',url]))
    assert data.get('features') and not data.get('exceededTransferLimit'),str(data)[:180]
    out.write_text(json.dumps(data))
    out.with_suffix('.url').write_text(url+'\n')
    print(layer,len(data['features']))
